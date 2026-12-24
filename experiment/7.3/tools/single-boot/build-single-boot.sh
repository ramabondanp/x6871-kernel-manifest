#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Experimental M4 only. Start in the Repo 7.3 workspace.
set -euo pipefail
umask 077
source "$(dirname "$0")/../../profile.env"
experimental=0
incremental=0
positional=()
ksu_args=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --incremental)
            incremental=1
            shift
            ;;
        --experimental)
            experimental=1
            shift
            ;;
        --with-kernelsu|--with-ksu)
            ksu_args=(--with-kernelsu)
            shift
            ;;
        --kernelsu-ramdisk|--ksu-ramdisk)
            [[ $# -ge 2 ]] || die "Berikan path ramdisk KernelSU"
            ksu_args=(--kernelsu-ramdisk "$(realpath "$2")")
            shift 2
            ;;
        -*)
            die "Opsi tidak dikenal: $1"
            ;;
        *)
            positional+=("$1")
            shift
            ;;
    esac
done
(( experimental == 1 && ${#positional[@]} == 2 )) ||
    die "Gunakan --experimental [--incremental] [--with-kernelsu | --kernelsu-ramdisk PATH] LAB_M3 WORK_M4"
lab=$(realpath "${positional[0]}")
[[ ! -L ${positional[1]} ]] || die "Symlink work M4 tidak diizinkan"
work=$(realpath -m "${positional[1]}")
manifest=$(realpath "$PROFILE/../..")
[[ $work != "$WS/"* && $work != "$lab/"* && $work != "$manifest/"* ]] || die "Pisahkan output M4"
[[ ! -e "$lab/common/gki/aarch64/abi.stg" ]] || die "Tinjau ABI resmi pada pin ini"
if [[ -n ${ABI_PROVISIONAL:-} ]]; then
    ABI_PROVISIONAL_PATH=$(realpath -e "$ABI_PROVISIONAL") ||
        die "STG Gerrit 4468023 PS6 tidak ditemukan: $ABI_PROVISIONAL"
    ABI_PROVISIONAL=$ABI_PROVISIONAL_PATH
    export ABI_PROVISIONAL
    echo "f0498e2f97d950ad30931896a57de0df2d85c55fa701c2055029419f682cb072  $ABI_PROVISIONAL" | sha256sum -c -
else
    unset ABI_PROVISIONAL || true
fi
mode=cold
if [[ -e $work ]]; then
    (( incremental )) && [[ -f "$work/.m4-cache.json" ]] ||
        die "Gunakan work baru atau cache --incremental yang lengkap"
    mode=warm
else
    mkdir "$work"
fi
exec 7<"$work"
flock -n 7 || die "Work M4 sedang digunakan"
timed_step M3.audit "$PROFILE/tools/build/build-full.sh" "$lab" audit
exec 8>"$lab/.full.lock"
flock 8
(cd "$lab" && sha256sum -c gki/m1/SHA256SUMS)
if [[ $mode == cold ]]; then
    start=$SECONDS
    ln -s "$WS/prebuilts" "$work/prebuilts"
    git clone --quiet --shared "$lab/common" "$work/common"
    cd "$work/common"
    if [[ -d $lab/single_boot ]]; then
        # A shallow clone need not share unreachable index objects.
        git -C "$lab/common" diff --cached --binary HEAD | git apply --index
        [[ $(git write-tree) == $(git -C "$lab/common" write-tree) ]] || die "Tree pilot berbeda"
    else
        [[ $(git write-tree) == $(git -C "$lab/common" write-tree) ]] || die "Tree M3 berbeda"
        m4_series="$PROFILE/patches/single-boot"
        mapfile -t m4_patches < <(grep -Ev '^[[:space:]]*(#|$)' "$m4_series/series")
        [[ ${#m4_patches[@]} -gt 0 ]] || die "Seri patch M4 kosong"
        for patch in "${m4_patches[@]}"; do
            git apply --index "$m4_series/$patch"
        done
        git diff --cached --check
        for ((i=${#m4_patches[@]}-1; i>=0; i--)); do
            git apply --index -R "$m4_series/${m4_patches[i]}"
        done
        [[ $(git write-tree) == $(git -C "$lab/common" write-tree) ]] || die "Patch M4 tidak reversibel"
        for patch in "${m4_patches[@]}"; do
            git apply --index "$m4_series/$patch"
        done
    fi
    echo "[time] M4.source $((SECONDS - start))s" >&2
fi
cd "$WS"
cache=(python3 -B "$PROFILE/tools/single-boot/m4cache.py")
if (( incremental )); then
    timed_step M4.cache-check "${cache[@]}" "$mode" "$WS" "$lab" "$work"
fi
if [[ $mode == cold ]]; then
    timed_step M4.base "$PROFILE/tools/single-boot/relink.sh" "$lab" "$work" base
else
    echo "[M4] cache hit: vmlinux, symvers, single_boot_dlkm.ko"
fi
if (( incremental )); then
    ksu_args+=(--incremental)
fi
timed_step M4.finish "$PROFILE/tools/single-boot/finish.sh" "$lab" "$work" "${ksu_args[@]}"
if (( incremental )); then
    timed_step M4.cache-save "${cache[@]}" save "$WS" "$lab" "$work"
fi
