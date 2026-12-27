#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Audit the M4 relink against the ABI of the same build.
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
with_stg=0
if [[ ${1:-} == --with-stg ]]; then
    with_stg=1
    shift
fi
[[ $# == 3 || $# == 4 ]] || die "Gunakan [--with-stg] LAB_M3 WORK_M4 LAPORAN_BARU [STG_SEBELUMNYA]"
lab=$(realpath "$1")
work=$(realpath "$2")
report=$(realpath -m "$3")
previous=""
if [[ $# == 4 ]]; then
    with_stg=1
    previous=$(realpath -e "$4")
    [[ -f $previous ]] || die "STG sebelumnya bukan berkas: $previous"
fi
[[ $report != "$WS/"* && $report != "$work/"* && $report != "$lab/"* ]] || die "Pisahkan laporan"
[[ ! -e $report && ! -L $report ]] || die "Laporan sudah ada: $report"
args=()
if (( with_stg )); then
    # Alat STG hanya dipakai untuk diagnostik yang diminta dan disediakan pengguna.
    stg=$(realpath -e "${STG:-stg-belum-diisi}") && diffbin=$(realpath -e "${STGDIFF:-stgdiff-belum-diisi}") ||
        die "Isi STG dan STGDIFF dengan path biner dari https://android.googlesource.com/platform/external/stg"
    [[ -x $stg && -x $diffbin ]] || die "Biner STG atau STGDIFF tidak dapat dijalankan"
    export STG="$stg" STGDIFF="$diffbin"
    args=(--with-stg)
    [[ -z $previous ]] || args+=(--previous-stg "$previous")
fi
exec 7<"$work"
flock -sn 7 || die "Work M4 sedang digunakan"
exec 8<"$lab/.full.lock"
flock -n 8 || die "Lab M3 sedang digunakan"
mkdir "$report"
verify_modules "$lab"
mods="$work/stage/rd/lib/modules"
root="$PROFILE/../.."
python3 -B "$root/tools/check-private-structs.py" --kver 7.3 --ws "$lab" | tee "$report/private.txt"
if ! python3 -B "$root/tools/scan-cfi-tracepoints.py" --vmlinux "$work/out/vmlinux" \
    --modules "$mods" --verbose > "$report/cfi.txt" 2>&1; then
    tail -n 10 "$report/cfi.txt" >&2
    die "Pemeriksaan KCFI gagal. Lihat $report/cfi.txt"
fi
tail -1 "$report/cfi.txt"
if grep -q '^SKIP ' "$report/cfi.txt"; then die "Pemindaian tidak lengkap"; fi
grep -q '^OK ' "$report/cfi.txt" || die "Tidak ada pasangan KCFI"
exec python3 -B "$PROFILE/tools/audit/verify-m5.py" --lab "$lab" --work "$work" \
    --single-boot-dir "$mods" --report "$report/report.json" "${args[@]}"
