#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Compare the M4 relink with the active full build ABI or provisional PS6.
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
mode=ps6
with_stg=0
if [[ ${1:-} == --local ]]; then
    mode=local
    shift
fi
if [[ $mode == local ]]; then
    if [[ ${1:-} == --with-stg ]]; then
        with_stg=1
        shift
    fi
    [[ $# == 3 || $# == 4 ]] ||
        die "Gunakan --local [--with-stg] LAB_M3 WORK_M4 LAPORAN_BARU [STG_SEBELUMNYA]"
    lab=$(realpath "$1")
    work=$(realpath "$2")
    report=$(realpath -m "$3")
    previous=""
    if [[ $# == 4 ]]; then
        with_stg=1
        previous=$(realpath -e "$4")
        [[ -f $previous ]] || die "STG sebelumnya bukan berkas: $previous"
    fi
else
    [[ $# == 4 ]] || die "Gunakan [--local] LAB_M3 WORK_M4 ACUAN LAPORAN_BARU"
    lab=$(realpath "$1")
    work=$(realpath "$2")
    reference=$(realpath -e "$3")
    report=$(realpath -m "$4")
fi
[[ $report != "$WS/"* && $report != "$work/"* && $report != "$lab/"* ]] || die "Pisahkan laporan"
if [[ $mode == local ]]; then
    [[ ! -e $report && ! -L $report ]] || die "Laporan sudah ada: $report"
else
    echo "f0498e2f97d950ad30931896a57de0df2d85c55fa701c2055029419f682cb072  $reference" | sha256sum -c -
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
if [[ $mode == local && $with_stg == 0 ]]; then
    exec python3 -B "$PROFILE/tools/audit/verify-m5.py" --lab "$lab" --work "$work" \
        --single-boot-dir "$mods" --local --report "$report/report.json"
fi

# Alat STG hanya dipakai untuk diagnostik yang diminta dan disediakan pengguna.
stg=$(realpath -e "${STG:-stg-belum-diisi}") && diffbin=$(realpath -e "${STGDIFF:-stgdiff-belum-diisi}") ||
    die "Isi STG dan STGDIFF dengan path biner dari https://android.googlesource.com/platform/external/stg"
[[ -x $stg && -x $diffbin ]] || die "Biner STG atau STGDIFF tidak dapat dijalankan"
if [[ $mode == local ]]; then
    export STG="$stg" STGDIFF="$diffbin"
    args=(--lab "$lab" --work "$work" --single-boot-dir "$mods"
          --local --with-stg --report "$report/report.json")
    [[ -z $previous ]] || args+=(--previous-stg "$previous")
    exec python3 -B "$PROFILE/tools/audit/verify-m5.py" "${args[@]}"
fi
(
    cd "$lab/kernel"
    mapfile -t modules < <(sed 's/\.o$/.ko/' modules.order)
    "$stg" --files '*.h' --output "$report/full.stg" --elf "$work/out/vmlinux" "${modules[@]}"
    { echo '[abi_symbol_list]'; sed 's/^/  /' "$lab/gki/abi_symbollist.raw"; } > "$report/abi_symbollist"
    "$stg" --symbols ":$report/abi_symbollist" \
        --stg "$report/full.stg" --output "$report/m4.stg"
)
rc=0
"$diffbin" --stg "$reference" "$report/m4.stg" --format short -o "$report/short.txt" || rc=$?
[[ $rc == 0 || $rc == 4 ]] || exit "$rc"
python3 -B "$PROFILE/tools/audit/verify-m5.py" --lab "$lab" --work "$work" --single-boot-dir "$mods" \
    --provisional "$reference" --local-stg "$report/m4.stg" --report "$report/report.json"
exit "$rc"
