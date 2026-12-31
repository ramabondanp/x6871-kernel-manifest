#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Dari ws dengan kernel uji x86_64 milik check-trans-sched-vm.sh.
set -euo pipefail
lab=$(realpath "$1")
dir=$(dirname "$(realpath "$0")")
out=$(mktemp -d "${TMPDIR:?}/iris-vm.XXXXXXXX")
echo "$out"
export PATH="$PWD/toolchain/bin:$PATH"
for n in kasan kcsan; do
	k="$TMPDIR/trans-sched-vm/$n/k"
	m="$out/$n"
	if [[ $n == kasan ]]; then
		grep -qx CONFIG_KASAN_GENERIC=y "$k/.config"
		grep -qx CONFIG_PROVE_LOCKING=y "$k/.config"
	else
		grep -qx CONFIG_KCSAN_STRICT=y "$k/.config"
	fi
	grep -q "^7\.4\." "$k/include/config/kernel.release"
	extra=()
	if [[ ! -e $k/Module.symvers ]]; then
		extra=(KBUILD_EXTRA_SYMBOLS="$k/vmlinux.symvers")
	fi
	mkdir -p "$m/root"
	cp "$dir/iris-vm.c" "$m/"
	python3 -B "$dir/iris-vm.py" "$lab" > "$m/iris.inc"
	echo 'obj-m := iris-vm.o' > "$m/Kbuild"
	make -s -C "$lab/common" O="$k" ARCH=x86_64 LLVM=1 M="$m" "${extra[@]}" \
		'CFLAGS_iris-vm.mod.o=$(CC_FLAGS_CFI)' 'CFLAGS_.module-common.o=$(CC_FLAGS_CFI)' \
		modules 2>"$m/build.log" || { cat "$m/build.log"; exit 1; }
	cp "$m/iris-vm.ko" "$m/root/"
	gcc -static -x c -o "$m/root/init" - <<'C'
#include <fcntl.h>
#include <stdio.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <unistd.h>
int main(void)
{
	if (syscall(SYS_finit_module, open("/iris-vm.ko", O_RDONLY), "", 0))
		perror("finit_module");
	reboot(RB_AUTOBOOT);
}
C
	(cd "$m/root" && find . | busybox cpio -o -H newc 2>/dev/null) >"$m/init.cpio"
	timeout 210 qemu-system-x86_64 -accel tcg,thread=multi -cpu max -smp 4 -m 1G \
		-nographic -no-reboot -kernel "$k/arch/x86/boot/bzImage" -initrd "$m/init.cpio" \
		-append "console=ttyS0 rdinit=/init panic=-1 oops=panic kcsan.skip_watch=400" \
		</dev/null >"$m/vm.log" 2>&1
	grep -aH 'IRIS PASS' "$m/vm.log"
	if grep -aE 'BUG:|WARNING:|Oops|Kernel panic|CFI failure|IRIS FAIL' "$m/vm.log"; then
		exit 1
	fi
done
