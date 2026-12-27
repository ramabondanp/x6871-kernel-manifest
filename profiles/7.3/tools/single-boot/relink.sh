#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Relink the finished kernel with its embedded initramfs. Use build-single-boot.sh.
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
LAB=$(realpath "$1")
work=$(realpath "$2")
step=$3
src="$LAB/common"
out="$work/out"
gki="$LAB/gki"
reuse="$PROFILE/tools/single-boot/reuse.py"
if [[ $step == base ]]; then
    python3 -B "$reuse" copy "$LAB" "$out"
    cp "$gki/Module.symvers" "$gki/vmlinux.symvers" "$out/"
elif [[ $step == image ]]; then
    cmp "$out/.config" "$gki/.config"
    test -s "$out/vmlinux.a"
    # Invoke the final make directly. GNU make does not pass -o to a
    # recursive make, including the usual make -C source O=out trampoline.
    relink=(kbuild make --no-print-directory -C "$out" -f "$src/Makefile" O="$out"
            -j"$JOBS" "${TOOL_ARGS[@]}" V=1
            -o include/config/auto.conf -o include/config/auto.conf.cmd -o prepare)
    # Force a fresh incbin, including when the new file has an old mtime.
    unlink "$out/usr/initramfs_inc_data"
    unlink "$out/usr/initramfs_data.o"
    {
        "${relink[@]}" CONFIG_INITRAMFS_SOURCE="$work/initramfs.cpio.zst" usr/initramfs_data.o || exit 1
        cmp "$out/usr/initramfs_inc_data" "$work/initramfs.cpio.zst" || exit 1
        # The thin archive already references usr/initramfs_data.o.
        # Invalidate the aggregate without walking the kernel again.
        touch -c "$out/vmlinux.a" || exit 1
        "${relink[@]}" -o . -o vmlinux.a Image Image.lz4 modpost
    } 2>&1 | tee "$work/relink.log"
    python3 -B "$reuse" trace "$work"
    cmp "$out/.config" "$gki/.config"
else
    die "Tahap relink tidak dikenal"
fi
grep -qx CONFIG_SINGLE_BOOT_LOADER=y "$out/.config"
cmp "$out/include/config/kernel.release" "$gki/include/config/kernel.release"
cmp "$out/certs/signing_key.x509" "$gki/signing_key.x509"
test -s "$out/vmlinux.symvers"
cmp <(sort "$out/vmlinux.symvers") <(sort "$gki/vmlinux.symvers")
if [[ $step == base ]]; then
    mkdir -p "$work/trigger"
    cp "$PROFILE/../../tools/single-boot/"{Makefile,single_boot_dlkm.c} "$work/trigger/"
    kmake "$out" V=1 M="$work/trigger" modules 2>&1 | tee "$work/trigger.log"
fi
