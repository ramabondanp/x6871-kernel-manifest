#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# End-to-end 7.3 full + Single Boot + local ABI. Run from the Repo workspace.
set -euo pipefail
umask 077
start=$SECONDS
cache=()
compiler_cache=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --auto|--low-resource) export BUILD_MODE=${1#--}; shift ;;
        --ccache) compiler_cache=1; shift ;;
        --incremental) cache=(--incremental); shift ;;
        --development) export ZSTD_LEVEL=${ZSTD_LEVEL:-10}; shift ;;
        -*) echo "Opsi tidak dikenal: $1" >&2; exit 2 ;;
        *) break ;;
    esac
done
source "$(dirname "$0")/profile.env"
[[ $# == 3 ]] || die "Pemakaian: build-kernelsu.sh [--auto|--low-resource] [--ccache] [--incremental] [--development] LAB WORK LAPORAN_BARU"
export ZSTD_LEVEL=${ZSTD_LEVEL:-19}
[[ $ZSTD_LEVEL =~ ^([1-9]|1[0-9])$ ]] || die "ZSTD_LEVEL harus 1..19"
lab=$(realpath -m "$1")
work=$(realpath -m "$2")
report=$(realpath -m "$3")
[[ ! -L $1 && ! -L $2 && ! -L $3 && ! -e $report ]] || die "Gunakan lokasi asli dan laporan baru"
[[ $lab != "$work" && $lab != "$work/"* && $work != "$lab/"* &&
   $lab != "$WS" && $work != "$WS" && $lab != "$WS/"* && $work != "$WS/"* &&
   $report != "$lab" && $report != "$work" &&
   $report != "$WS/"* && $report != "$lab/"* && $report != "$work/"* ]] ||
    die "Pisahkan workspace, lab, work dan laporan"
echo "[resource] CPU=$BUILD_CPUS RAM=${BUILD_RAM_MIB}MiB Kbuild=$JOBS Bazel=$BAZEL_JOBS heap=${JVM_MIB}MiB (0=JVM default) Zstd=$ZSTD_LEVEL" >&2
[[ -d ${lab%/*}/ && -d ${work%/*}/ && -d ${report%/*}/ ]] || die "Direktori induk belum ada"
exec 6>>"$lab.pipeline.lock"
flock -n 6 || die "Lab sedang digunakan"
if (( compiler_cache )); then
    command -v ccache >/dev/null || die "--ccache memerlukan ccache 4.x"
    [[ ! -e $lab || -f $lab/cache/ccache.conf ]] || die "Gunakan lab baru untuk --ccache"
fi
if [[ -e $work ]]; then
    (( ${#cache[@]} )) && [[ -f $work/.m4-cache.json ]] ||
        die "Work sudah ada, gunakan cache --incremental yang lengkap atau work baru"
fi
if [[ -d $lab ]]; then
    (( ${#cache[@]} )) || die "Gunakan lab baru atau --incremental"
    timed_step M3.refresh "$PROFILE/tools/build/refresh-full-modules.sh" "$lab"
else
    timed_step M3.source "$PROFILE/prepare-full.sh" "$lab"
    if (( compiler_cache )); then
        "$PROFILE/tools/build/compiler-cache.sh" "$lab" init
    fi
    for step in gki prepare; do
        timed_step "M3.$step" "$PROFILE/build-full.sh" "$lab" "$step"
    done
fi
cache_stats() (
    if [[ -f $lab/cache/ccache.conf ]]; then
        echo "[ccache] $1" >&2
        for key in "${!CCACHE_@}"; do unset "$key"; done
        CCACHE_CONFIGPATH="$lab/cache/ccache.conf" "$lab/cache/ccache" --show-stats >&2
    fi
)
cache_stats M3
timed_step M3.modules "$PROFILE/build-full.sh" "$lab" modules
# M4 owns the single mandatory M3 audit.
timed_step M4 "$PROFILE/tools/single-boot/build-single-boot.sh" --experimental --with-kernelsu \
    "${cache[@]}" "$lab" "$work"
cache_stats M4
timed_step M5.local "$PROFILE/tools/abi/audit-m5.sh" --local "$lab" "$work" "$report"
echo "[time] total $((SECONDS - start))s" >&2
