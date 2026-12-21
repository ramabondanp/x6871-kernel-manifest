#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# End-to-end 7.3 full + Single Boot + local ABI. Run from the Repo workspace.
set -euo pipefail
umask 077
start=$SECONDS
cache=()
compiler_cache=0
reuse=auto
clean=0
source_only=0
out=
previous=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --auto|--low-resource) export BUILD_MODE=${1#--}; shift ;;
        --clean) clean=1; shift ;;
        --prepare-only) source_only=1; shift ;;
        --reuse-gki|--no-reuse-gki)
            mode=1
            [[ $1 == --reuse-gki ]] || mode=0
            [[ $reuse == auto || $reuse == "$mode" ]] || {
                echo "Pilih salah satu dari --reuse-gki dan --no-reuse-gki" >&2
                exit 2
            }
            reuse=$mode
            shift
            ;;
        --ccache) compiler_cache=1; shift ;;
        --incremental) cache=(--incremental); shift ;;
        --development) export ZSTD_LEVEL=${ZSTD_LEVEL:-10}; shift ;;
        -*) echo "Opsi tidak dikenal: $1" >&2; exit 2 ;;
        *) break ;;
    esac
done
source "$(dirname "$0")/profile.env"
export ZSTD_LEVEL=${ZSTD_LEVEL:-19}
[[ $ZSTD_LEVEL =~ ^([1-9]|1[0-9])$ ]] || die "ZSTD_LEVEL harus 1..19"
# Keep legacy invocations compatible. Never retry a failed relink in another mode.
if [[ $reuse == auto ]]; then
    reuse=$(( !compiler_cache && $# <= 1 ))
fi
export REUSE_GKI=$reuse
echo "[build] REUSE_GKI=$REUSE_GKI" >&2
if (( REUSE_GKI && (compiler_cache || $# > 1) )); then
    die "--reuse-gki memerlukan mode satu output tanpa --ccache"
fi
if (( compiler_cache )); then
    command -v ccache >/dev/null && [[ $(ccache --version) == "ccache version 4."* ]] ||
        die "--ccache memerlukan ccache 4.x"
fi
if (( $# <= 1 )); then
    target=${1-../out-7.3}
    [[ -n $target && ! -L $target ]] || die "Lokasi output tidak valid"
    out=$(realpath -m -- "$target")
    manifest=$(realpath "$PROFILE/../..")
    [[ $out != / && $out != "$WS" && $out != "$WS/"* && $WS != "$out/"* &&
       $out != "$manifest" && $out != "$manifest/"* && $manifest != "$out/"* ]] ||
        die "Pisahkan output dari workspace dan manifest"
    [[ -d $out ]] || mkdir -- "$out"
    # Keep fd 5 open across cleanup, all builds and publication of the audit.
    exec 5<"$out"
    flock -n 5 || die "Output sedang digunakan"
    python3 -B "$PROFILE/tools/build/verify-manifest.py" --ws "$WS" --full
    base_key=$(python3 -B "$PROFILE/tools/build/output.py" "$out" "$compiler_cache" "$clean" "$source_only")
    cache=(--incremental)
    set -- "$out/lab" "$out/work" "$out/audit"
    [[ ! -f $out/previous.stg ]] || previous=("$out/previous.stg")
    echo "[out] $out" >&2
elif (( $# != 3 || clean || source_only )); then
    die "Pemakaian: build-kernelsu.sh [--auto|--low-resource] [--reuse-gki|--no-reuse-gki] [--ccache] [--development] [--clean] [--prepare-only] [OUT] atau [--incremental] LAB WORK LAPORAN_BARU"
fi
lab=$(realpath -m "$1")
work=$(realpath -m "$2")
report=$(realpath -m "$3")
[[ ! -L $1 && ! -L $2 && ! -L $3 && ( ! -e $report || $source_only == 1 ) ]] || die "Gunakan lokasi asli dan laporan baru"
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
    [[ ! -e $lab || -f $lab/cache/ccache.conf ]] || die "Gunakan lab baru untuk --ccache"
fi
if [[ -e $work && $source_only == 0 ]]; then
    (( ${#cache[@]} )) && [[ -f $work/.m4-cache.json ]] ||
        die "Work sudah ada, gunakan cache --incremental yang lengkap atau work baru"
fi
need_gki=1
if [[ -d $lab ]]; then
    (( ${#cache[@]} )) || die "Gunakan lab baru atau --incremental"
    need_gki=0
    refresh=()
    if (( source_only )) || [[ -n $out && -f $lab/.source-ready ]]; then
        refresh=(--sources-only)
    fi
    timed_step M3.refresh "$PROFILE/tools/build/refresh-full-modules.sh" "$lab" "${refresh[@]}"
    if [[ -n $out && -d $lab ]]; then
        # Refresh pin inkremental sudah menyelaraskan lab/common ke pin
        # aktif; tandai lab siap agar tak dianggap reset penuh lagi.
        python3 -B "$PROFILE/tools/build/output.py" mark-config "$out" "$compiler_cache" >/dev/null
    fi
else
    timed_step M3.source "$PROFILE/prepare-full.sh" "$lab"
    if (( compiler_cache )); then
        "$PROFILE/tools/build/compiler-cache.sh" "$lab" init
    fi
    if (( source_only )); then
        python3 -B "$PROFILE/tools/build/output.py" mark-config "$out" "$compiler_cache" source >/dev/null
    fi
fi
if (( source_only )); then exit 0; fi
if [[ -n $out && -f $lab/.source-ready ]]; then
    need_gki=1
    unlink "$lab/.source-ready"
fi
if [[ -n $out && -f $lab/.gki-stale ]]; then
    need_gki=1
    unlink "$lab/.gki-stale"
fi
if (( need_gki )); then
    for step in gki prepare; do
        timed_step "M3.$step" "$PROFILE/build-full.sh" "$lab" "$step"
    done
    if [[ -n $out ]]; then
        python3 -B "$PROFILE/tools/build/output.py" mark-config "$out" "$compiler_cache" >/dev/null
    fi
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
timed_step M5.local "$PROFILE/tools/abi/audit-m5.sh" --local "$lab" "$work" "$report" "${previous[@]}"
if [[ -n $out ]]; then
    (cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
    sha256sum "$report/candidate.stg" | cut -d ' ' -f1 > "$report/.verified"
fi
echo "[time] total $((SECONDS - start))s" >&2
