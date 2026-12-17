#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Internal staging, relink and verification. No cached repack.
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
lab=$(realpath "$1")
work=$(realpath "$2")
shift 2
pack_extra=()
cache_args=()
if [[ -n ${KERNELSU_RAMDISK:-} ]]; then
    pack_extra+=(--kernelsu-ramdisk "$(realpath "$KERNELSU_RAMDISK")")
fi
while [[ $# -gt 0 ]]; do
    case "$1" in
        --incremental) cache_args=(--incremental); shift ;;
        --with-kernelsu|--with-ksu)
            pack_extra=(--with-kernelsu)
            shift
            ;;
        --kernelsu-ramdisk|--ksu-ramdisk)
            [[ $# -ge 2 ]] || die "Berikan path ramdisk KernelSU"
            pack_extra=(--kernelsu-ramdisk "$(realpath "$2")")
            shift 2
            ;;
        *)
            die "Opsi finish.sh tidak dikenal: $1"
            ;;
    esac
done
verify_full_modules "$lab/$TREE"
cmp "$PROFILE/full.lock" "$lab/full.lock"
export PATH="$WS/prebuilts/clang/host/linux-x86/clang-r596125/bin:$PATH:$lab/bazel-out/k8-opt-exec/bin/build/kernel/hermetic-tools"
zstd_level="${ZSTD_LEVEL:-19}"
[[ $zstd_level =~ ^[0-9]+$ ]] && (( zstd_level >= 1 && zstd_level <= 19 )) ||
    die "ZSTD_LEVEL tidak valid: $zstd_level (harus 1..19)"
timed_step M4.stage python3 -B "$PROFILE/tools/single-boot/stage.py" "$lab" "$work" "${cache_args[@]}"
if [[ -f $work/initramfs.cpio.new ]]; then
    mv -T "$work/initramfs.cpio.new" "$work/initramfs.cpio"
    timed_step M4.zstd zstd "-$zstd_level" -T"$JOBS" -B4M -q "$work/initramfs.cpio" \
        -o "$work/initramfs.cpio.zst.new"
    mv -T "$work/initramfs.cpio.zst.new" "$work/initramfs.cpio.zst"
    timed_step M4.image "$PROFILE/tools/single-boot/relink.sh" "$lab" "$work" image
fi
verify_full_modules "$lab/$TREE"
timed_step M4.verify python3 -B "$PROFILE/tools/single-boot/verify-single-boot.py" "$lab" "$work"
timed_step M4.pack python3 -B "$PROFILE/tools/single-boot/pack.py" "$lab" "$work" \
    "$MAX_IMAGE_MIB" "$BOOT_SIZE_MIB" "${pack_extra[@]}" "${cache_args[@]}"
