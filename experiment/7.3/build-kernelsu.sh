#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# End-to-end 7.3 full + Single Boot + local ABI. Run from the Repo workspace.
set -euo pipefail
umask 077
source "$(dirname "$0")/profile.env"
start=$SECONDS
cache=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --incremental) cache=(--incremental); shift ;;
        --development) export ZSTD_LEVEL=${ZSTD_LEVEL:-10}; shift ;;
        -*) die "Opsi tidak dikenal: $1" ;;
        *) break ;;
    esac
done
[[ $# == 3 ]] || die "Pemakaian: build-kernelsu.sh [--incremental] [--development] LAB WORK LAPORAN_BARU"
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
export JOBS
[[ -d ${lab%/*}/ && -d ${work%/*}/ && -d ${report%/*}/ ]] || die "Direktori induk belum ada"
exec 6>>"$lab.pipeline.lock"
flock -n 6 || die "Lab sedang digunakan"
if [[ -e $work ]]; then
    (( ${#cache[@]} )) && [[ -f $work/.m4-cache.json ]] ||
        die "Work sudah ada, gunakan cache --incremental yang lengkap atau work baru"
fi
if [[ -d $lab ]]; then
    (( ${#cache[@]} )) || die "Gunakan lab baru atau --incremental"
    timed_step M3.refresh "$PROFILE/tools/build/refresh-full-modules.sh" "$lab"
    mgk_inputs "$lab" | sha256sum | cmp - "$lab/out_bazel_7.3/m2/mgk-inputs.sha256" ||
        die "Input MGK berubah atau belum tercatat, gunakan lab baru"
else
    timed_step M3.source "$PROFILE/prepare-full.sh" "$lab"
    for step in gki prepare; do
        timed_step "M3.$step" "$PROFILE/build-full.sh" "$lab" "$step"
    done
fi
for step in objects in-tree link runtime; do
    timed_step "M3.$step" "$PROFILE/build-full.sh" "$lab" "$step"
done
# M4 owns the single mandatory M3 audit.
timed_step M4 "$PROFILE/tools/single-boot/build-single-boot.sh" --experimental --with-kernelsu \
    "${cache[@]}" "$lab" "$work"
timed_step M5.local "$PROFILE/tools/abi/audit-m5.sh" --local "$lab" "$work" "$report"
echo "[time] total $((SECONDS - start))s" >&2
