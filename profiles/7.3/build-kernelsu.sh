#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bangun kernel, modul dan dua image Single Boot, lalu audit ABI lokal. Jalankan dari ws.
set -euo pipefail
umask 077
start=$SECONDS
# Pin uji dibangun dari salinan manifest agar repo tetap bersih.
for arg in "$@"; do
    [[ $arg != --pin ]] || exec "$(dirname "$0")/tools/build/trial-pins.sh" "$@"
done
clean=0
source_only=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --auto|--low-resource) export BUILD_MODE=${1#--} ;;
        --clean) clean=1 ;;
        --prepare-only) source_only=1 ;;
        --ccache) export USE_CCACHE=1 ;;
        --development) export ZSTD_LEVEL=${ZSTD_LEVEL:-10} ;;
        -*) echo "Opsi tidak dikenal: $1" >&2; exit 2 ;;
        *) break ;;
    esac
    shift
done
source "$(dirname "$0")/profile.env"
[[ $# -le 1 ]] || die "Pemakaian: build-kernelsu.sh [--pin common|device|vendor=SHA]... [--auto|--low-resource] [--ccache] [--development] [--clean] [--prepare-only] [OUT]"
export ZSTD_LEVEL=${ZSTD_LEVEL:-19}
[[ $ZSTD_LEVEL =~ ^([1-9]|1[0-9])$ ]] || die "ZSTD_LEVEL harus 1..19"
if [[ ${USE_CCACHE:-0} == 1 ]]; then
    command -v ccache >/dev/null && [[ $(ccache --version) == "ccache version 4."* ]] ||
        die "--ccache memerlukan ccache 4.x"
fi
target=${1-../out-7.3}
[[ -n $target && ! -L $target ]] || die "Lokasi output tidak valid"
out=$(realpath -m -- "$target")
manifest=$(realpath "$PROFILE/../..")
[[ $out != / && $out != "$WS" && $out != "$WS/"* && $WS != "$out/"* &&
   $out != "$manifest" && $out != "$manifest/"* && $manifest != "$out/"* ]] ||
    die "Pisahkan output dari workspace dan manifest"
[[ -d $out ]] || mkdir -- "$out"
# Kunci fd 5 dipegang selama pembersihan, build dan audit.
exec 5<"$out"
flock -n 5 || die "Output sedang digunakan"
python3 -B "$PROFILE/tools/build/output.py" "$out" "$(config_key)" "$(kernel_key)" "$clean"
lab=$out/lab
work=$out/work
echo "[out] $out" >&2
echo "[resource] CPU=$BUILD_CPUS RAM=${BUILD_RAM_MIB}MiB Kbuild=$JOBS Zstd=$ZSTD_LEVEL" >&2
exec 6>>"$lab.pipeline.lock"
flock -n 6 || die "Lab sedang digunakan"
timed_step source "$PROFILE/tools/build/source.sh" "$lab"
if (( source_only )); then exit 0; fi
timed_step kernel "$PROFILE/tools/build/kernel.sh" "$lab"
timed_step modules "$PROFILE/tools/build/modules.sh" "$lab"
timed_step M4 "$PROFILE/tools/single-boot/build-single-boot.sh" --experimental --with-kernelsu \
    --incremental "$lab" "$work"
timed_step M5.local "$PROFILE/tools/audit/audit-m5.sh" --local "$lab" "$work" "$out/audit"
[[ ${USE_CCACHE:-0} != 1 ]] || ccache --show-stats >&2
(cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
echo "[time] total $((SECONDS - start))s" >&2
