#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Internal staging, relink and verification.
set -euo pipefail
source "$(dirname "$0")/../common.sh"
lab=$(realpath "$1")
work=$(realpath "$2")
verify_modules "$lab"
cmp "$PROFILE/full.lock" "$lab/full.lock"
timed_step image.stage python3 -B "$PROFILE/tools/image/stage.py" "$lab" "$work"
if [[ -f $work/initramfs.cpio.new ]]; then
    mv -T "$work/initramfs.cpio.new" "$work/initramfs.cpio"
    timed_step image.zstd zstd "-$ZSTD_LEVEL" -T"$JOBS" -B4M -q "$work/initramfs.cpio" \
        -o "$work/initramfs.cpio.zst.new"
    mv -T "$work/initramfs.cpio.zst.new" "$work/initramfs.cpio.zst"
    timed_step image.relink "$PROFILE/tools/image/relink.sh" "$lab" "$work" image
fi
verify_modules "$lab"
timed_step image.verify python3 -B "$PROFILE/tools/verify/single_boot.py" "$lab" "$work"
timed_step image.pack python3 -B "$PROFILE/tools/image/pack.py" "$lab" "$work" \
    "$MAX_IMAGE_MIB" "$BOOT_SIZE_MIB"
