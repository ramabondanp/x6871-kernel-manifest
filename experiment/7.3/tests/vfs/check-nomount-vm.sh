#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Jalankan NoMount dari lab di VM x86_64 dengan KASAN, lockdep dan kCFI.
set -euo pipefail

if [ $# -lt 1 ] || [ $# -gt 2 ]; then
	echo "Pemakaian: check-nomount-vm.sh LAB_FULL [DETIK_STRES]" >&2
	exit 2
fi
lab=$(realpath "$1")
detik=${2:-40}
dir=$(dirname "$(realpath "$0")")
common=$lab/common
out=${TMPDIR:?Tentukan TMPDIR}/nomount-vm
clang=$(printf '%s\n' "$lab"/prebuilts/clang/host/linux-x86/clang-r*/bin | tail -1)
[ -x "$clang/clang" ] || { echo "Toolchain lab tidak ditemukan" >&2; exit 1; }
for alat in qemu-system-x86_64 busybox mkfs.ext4 mkfs.f2fs mkfs.erofs gcc; do
	command -v "$alat" >/dev/null || { echo "Alat tidak tersedia: $alat" >&2; exit 1; }
done

mkdir -p "$out/k"
export PATH="$clang:$PATH"
buat() { make -s -C "$common" O="$out/k" ARCH=x86_64 LLVM=1 "$@"; }
buat tinyconfig
(cd "$out/k" && "$common/scripts/kconfig/merge_config.sh" -m -O . .config \
	"$dir/nomount-vm.config" >/dev/null)
buat olddefconfig
for opsi in NOMOUNT KASAN_GENERIC PROVE_LOCKING CFI EXT4_FS F2FS_FS EROFS_FS; do
	grep -q "^CONFIG_$opsi=y" "$out/k/.config" || { echo "CONFIG_$opsi tidak aktif" >&2; exit 1; }
done
buat -j"$(nproc)" bzImage

root=$out/root
rm -rf "$root" "$out"/*.log "$out"/*.img
mkdir -p "$root"/{bin,proc,sys,dev,m} "$root"/pohon/sys/{dir/sub,w,hl}
chmod 755 "$root"
cp "$(command -v busybox)" "$root/bin/busybox"
install -m 755 "$dir/nomount-vm-init.sh" "$root/init"
gcc -Wall -Wextra -Werror -O1 -static "$dir/nomount-vm.c" -o "$root/bin/nm-uji"
s=$root/pohon/sys
echo asli >"$s/dir/f1"
echo lain >"$s/dir/f2"
echo sub >"$s/dir/sub/s"
echo h >"$s/hl/h1"
ln "$s/hl/h1" "$s/hl/h2"
for i in $(seq 0 255); do echo "$i" >"$s/w/n$i"; done
chmod -R a+rX "$root/pohon"
mkfs.erofs "$out/target.img" "$root/pohon" >/dev/null 2>&1
(cd "$root" && find . | busybox cpio -o -H newc 2>/dev/null) >"$out/initramfs.cpio"

jalankan() { # SUMBER TARGET
	local n=$1-$2
	truncate -s 256M "$out/$n.ext4.img" "$out/$n.f2fs.img"
	mkfs.ext4 -q -F "$out/$n.ext4.img"
	mkfs.f2fs -q -f "$out/$n.f2fs.img" >/dev/null
	timeout $((detik + 180)) qemu-system-x86_64 -accel tcg,thread=multi -cpu max \
		-smp 2 -m 2G -nographic -no-reboot -kernel "$out/k/arch/x86/boot/bzImage" \
		-initrd "$out/initramfs.cpio" \
		-append "console=ttyS0 rdinit=/init panic=-1 oops=panic src=$1 target=$2 detik=$detik" \
		-drive "file=$out/$n.ext4.img,if=virtio,format=raw" \
		-drive "file=$out/$n.f2fs.img,if=virtio,format=raw" \
		-drive "file=$out/target.img,if=virtio,format=raw,read-only=on" \
		</dev/null >"$out/$n.log" 2>&1 || true
}
jalankan ext4 ext4 &
jalankan f2fs erofs &
wait
jalankan f2fs f2fs

# Lockdep selalu melaporkan penguncian direktori virtual lalu sumber yang
# sekelas. Laporan itu diabaikan bila kedua kunci memang berbeda.
hasil=0
for log in "$out"/*.log; do
	n=$(basename "$log" .log)
	teks=$(tr -d '\r' <"$log")
	masalah=$(grep -aE '(^|: )GAGAL|KASAN:|Oops|Kernel panic|CFI failure|list_(add|del) corruption|refcount_t:|^WARNING: [a-z]+/' \
		<<<"$teks" || true)
	kunci=$({ grep -aA8 'recursive locking detected' <<<"$teks" || true; } |
		{ grep -aoE '^ff[0-9a-f]+ ' || true; } | sort -u | wc -l)
	if [ -z "$masalah" ] && [ "$kunci" != 1 ] && grep -q '^=== SELESAI' <<<"$teks"; then
		echo "lulus: $n ($(grep -c '^lulus:' <<<"$teks") pemeriksaan)"
	else
		echo "GAGAL: $n"
		printf '%s\n' "$masalah"
		hasil=1
	fi
done
exit $hasil
