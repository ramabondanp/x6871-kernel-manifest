#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Internal staging, relink and verification.
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
lab=$(realpath "$1")
work=$(realpath "$2")
verify_modules "$lab"
cmp "$PROFILE/full.lock" "$lab/full.lock"
zstd_level="${ZSTD_LEVEL:-19}"
[[ $zstd_level =~ ^[0-9]+$ ]] && (( zstd_level >= 1 && zstd_level <= 19 )) ||
    die "ZSTD_LEVEL tidak valid: $zstd_level (harus 1..19)"
timed_step M4.stage python3 -B "$PROFILE/tools/single-boot/stage.py" "$lab" "$work"
if [[ -f $work/initramfs.cpio.new ]]; then
    mv -T "$work/initramfs.cpio.new" "$work/initramfs.cpio"
    timed_step M4.zstd zstd "-$zstd_level" -T"$JOBS" -B4M -q "$work/initramfs.cpio" \
        -o "$work/initramfs.cpio.zst.new"
    mv -T "$work/initramfs.cpio.zst.new" "$work/initramfs.cpio.zst"
    timed_step M4.image "$PROFILE/tools/single-boot/relink.sh" "$lab" "$work" image
fi
verify_modules "$lab"
timed_step M4.verify python3 -B "$PROFILE/tools/single-boot/verify-single-boot.py" "$lab" "$work"
timed_step M4.pack python3 -B "$PROFILE/tools/single-boot/pack.py" "$lab" "$work" \
    "$MAX_IMAGE_MIB" "$BOOT_SIZE_MIB"
