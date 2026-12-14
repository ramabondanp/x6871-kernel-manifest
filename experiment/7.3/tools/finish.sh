#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Internal staging, relink and verification. No cached repack.
set -euo pipefail
source "$(dirname "$0")/../profile.env"
lab=$(realpath "$1")
work=$(realpath "$2")
shift 2
pack_extra=()
if [[ -n ${KERNELSU_RAMDISK:-} ]]; then
    pack_extra+=(--kernelsu-ramdisk "$(realpath "$KERNELSU_RAMDISK")")
fi
while [[ $# -gt 0 ]]; do
    case "$1" in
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
python3 -B "$PROFILE/tools/stage.py" "$lab" "$work"
zstd_level="${ZSTD_LEVEL:-19}"
[[ $zstd_level =~ ^[0-9]+$ ]] && (( zstd_level >= 1 && zstd_level <= 19 )) ||
    die "ZSTD_LEVEL tidak valid: $zstd_level (harus 1..19)"
zstd "-${zstd_level}" -T"${JOBS:-2}" -B4M -q "$work/initramfs.cpio" -o "$work/initramfs.cpio.zst"
"$PROFILE/tools/relink.sh" "$lab" "$work" image
verify_full_modules "$lab/$TREE"
python3 -B "$PROFILE/tools/verify-single-boot.py" "$lab" "$work"
python3 -B "$PROFILE/tools/pack.py" "$lab" "$work" "$MAX_IMAGE_MIB" "$BOOT_SIZE_MIB" "${pack_extra[@]}"
