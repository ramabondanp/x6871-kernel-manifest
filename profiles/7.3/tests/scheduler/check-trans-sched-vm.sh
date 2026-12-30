#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Uji konkurensi trans/ux.c dan trans/balance.c asli di VM x86_64 dengan KASAN, lockdep dan KCSAN.
set -euo pipefail

if [ $# -lt 1 ] || [ $# -gt 3 ]; then
	echo "Pemakaian: check-trans-sched-vm.sh LAB_FULL [DETIK] [SUMBER_DEVICE]" >&2
	exit 2
fi
lab=$(realpath "$1")
detik=${2:-30}
device=$(realpath "${3:-$lab/kernel_device_modules-7.3}")
dir=$(dirname "$(realpath "$0")")
common=$lab/common
sched=$device/drivers/misc/mediatek/sched
out=${TMPDIR:?Tentukan TMPDIR}/trans-sched-vm
clang=$PWD/toolchain/bin
[ -x "$clang/clang" ] || { echo "Jalankan dari direktori ws" >&2; exit 1; }
for alat in qemu-system-x86_64 busybox gcc; do
	command -v "$alat" >/dev/null || { echo "Alat tidak tersedia: $alat" >&2; exit 1; }
done
export PATH="$clang:$PATH"

buat() { make -s -C "$common" O="$k" ARCH=x86_64 LLVM=1 "$@"; }
siapkan() { # VARIAN OPSI...
	local n=$1 opsi
	local -a cfi=()
	k=$out/$n/k m=$out/$n/m root=$out/$n/root
	shift
	mkdir -p "$k"
	buat tinyconfig
	{ cat "$dir/trans-sched-vm.config"; printf 'CONFIG_%s=y\n' "$@"; } >"$k/uji.config"
	(cd "$k" && "$common/scripts/kconfig/merge_config.sh" -m -O . .config uji.config >/dev/null)
	buat olddefconfig
	for opsi in ANDROID_VENDOR_HOOKS MODULE_UNLOAD CFI SMP PREEMPT "$@"; do
		grep -q "^CONFIG_$opsi=y" "$k/.config" ||
			{ echo "CONFIG_$opsi tidak aktif" >&2; return 1; }
	done
	buat -j"$(nproc)" bzImage modules_prepare
	rm -rf "${m:?}" "${root:?}"
	mkdir -p "$m"/sched/{trans,uji,eas} "$m/task_turbo" "$root"/{proc,dev}
	cp "$sched"/trans/{ux.c,balance.c,*.h} "$m/sched/trans/"
	cp "$sched/eas/balance.h" "$m/sched/eas/"
	cp "$sched/trans_sched.h" "$m/sched/"
	cp "$device/drivers/misc/mediatek/task_turbo/binder_inherit.h" "$m/task_turbo/"
	cp "$dir/trans-sched-vm.c" "$m/sched/uji/race_main.c"
	cp "$dir/trans-hooks-vm.c" "$m/sched/uji/hooks.c"
	cp "$dir/trans-balance-vm.c" "$m/sched/uji/balance.c"
	cat >"$m/sched/Kbuild" <<-'EOF'
	ccflags-y := -I$(src) -I$(srctree)/kernel -DCONFIG_MTK_SCHED_VIP_TASK=1 -DCONFIG_TRAN_SCHED_INTERFACE=1
	obj-m := race.o trans_sched.o
	race-y := uji/race_main.o uji/hooks.o
	trans_sched-y := trans/ux.o uji/balance.o
	EOF
	# Makefile.modfinal di 7.4 melepas CFI pada objek metadata. KCSAN
	# menambah tsan.module_ctor yang dipanggil lewat pointer oleh kernel.
	if [[ $n == kcsan ]]; then
		cfi=('CFLAGS_race.mod.o=$(CC_FLAGS_CFI)'
		     'CFLAGS_trans_sched.mod.o=$(CC_FLAGS_CFI)'
		     'CFLAGS_.module-common.o=$(CC_FLAGS_CFI)')
	fi
	buat KBUILD_MODPOST_WARN=1 M="$m/sched" "${cfi[@]}" modules 2>"$out/$n/modul.log" ||
		{ cat "$out/$n/modul.log" >&2; return 1; }
	cp "$m"/sched/{race,trans_sched}.ko "$root/"
	gcc -Wall -Wextra -Werror -O1 -static -I "$sched/trans" \
		"$dir/trans-sched-vm-init.c" -o "$root/init"
	(cd "$root" && find . | busybox cpio -o -H newc 2>/dev/null) >"$out/$n/initramfs.cpio"
}
jalankan() { # VARIAN
	timeout $((detik + 120)) qemu-system-x86_64 -accel tcg,thread=multi -cpu max \
		-smp 4 -m 1G -nographic -no-reboot -kernel "$out/$1/k/arch/x86/boot/bzImage" \
		-initrd "$out/$1/initramfs.cpio" \
		-append "console=ttyS0 loglevel=5 rdinit=/init panic=-1 oops=panic kcsan.skip_watch=400 detik=$detik" \
		</dev/null >"$out/$1.log" 2>&1 || true
}

mkdir -p "$out"
rm -f "${out:?}/kasan.log" "${out:?}/kcsan.log"
siapkan kasan KASAN KASAN_GENERIC PROVE_LOCKING PROVE_RCU
siapkan kcsan KCSAN KCSAN_STRICT
jalankan kasan &
jalankan kcsan &
wait

# KCSAN juga melaporkan kode inti kernel. Hanya laporan yang memuat modul ini dihitung.
# Proses yang keluar menulis PF_EXITING tanpa penanda dan modul hanya memakainya sebagai petunjuk.
hasil=0
for n in kasan kcsan; do
	teks=$(tr -d '\r' <"$out/$n.log")
	masalah=$(grep -aE '^GAGAL|KASAN:|Oops|Kernel panic|CFI failure|list_(add|del) corruption|refcount_t:|WARNING:|INFO: task|soft lockup|BUG: (sleeping|spinlock|unable)|BUG: KCSAN.*(ux_|trans_)' \
		<<<"$teks" | grep -vE 'data-race in (do_exit|exit_signals) / ux_snapshot' || true)
	angka=$(grep -aE '^calls=' <<<"$teks" || true)
	grep -aE '^(tunggu|sendirian|binder) ' <<<"$teks" | sed "s/^/$n: /" || true
	if [ -z "$masalah" ] && grep -q '^=== SELESAI' <<<"$teks" &&
		grep -qE ' lent=[1-9].* nested=[1-9].* seen=[1-9].* bad=0$' <<<"$angka" &&
		grep -qE '^reload=[1-9][0-9]* newidle=[1-9][0-9]* tick=[1-9]' <<<"$teks" &&
		awk '/^tunggu balance=0/ { split($3, a, "="); mati += a[2]; n0++ }
		     /^tunggu balance=1/ { split($3, a, "="); hidup += a[2]; n1++ }
		     # Kunci jauh jarang, tetapi tugas yang tergeser tetap dipindahkan.
		     /^sendirian / { split($2, i, "="); split($3, k, "="); split($4, p, "=")
				     hemat = i[2] > 100 && k[2] * 4 < i[2] && p[2] >= 15 }
		     # Penerima Binder yang tergeser harus ditarik oleh modul.
		     /^binder / { split($3, t, "="); pinjam = t[2] >= 15 }
		     END { exit !(n0 == 2 && n1 == 2 && hidup * 2 < mati && hemat && pinjam) }' <<<"$teks"; then
		echo "lulus: $n, $angka $(grep -a '^reload=' <<<"$teks")"
	else
		echo "GAGAL: $n $angka"
		sort <<<"$masalah" | uniq -c | head -20
		hasil=1
	fi
done
exit $hasil
