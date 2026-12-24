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
if [[ -d $lab/single_boot ]]; then
    exec 7<"$work"
    flock -sn 7 || die "Work M4 sedang digunakan"
    exec 8<"$lab/.full.lock"
    flock -n 8 || die "Lab M3 sedang digunakan"
fi
mkdir "$report"
verify_full_modules "$lab/$TREE"
mods="$work/stage/rd/lib/modules"
root="$PROFILE/../.."
export PATH="$WS/prebuilts/clang/host/linux-x86/clang-r596125/bin:$PATH:$lab/bazel-out/k8-opt-exec/bin/build/kernel/hermetic-tools"
find_tool() {
    local name=$1 candidate
    for candidate in \
        "$WS/bazel-out/k8-opt-exec/bin/external/+new_kleaf_local_repository+stg/$name" \
        "$WS/bazel-out/k8-fastbuild/bin/external/+new_kleaf_local_repository+stg/$name" \
        "$WS/bazel-bin/external/+new_kleaf_local_repository+stg/$name" \
        "$lab/bazel-out/k8-opt-exec/bin/external/+new_kleaf_local_repository+stg/$name" \
        "$lab/bazel-out/k8-fastbuild/bin/external/+new_kleaf_local_repository+stg/$name" \
        "$lab/bazel-bin/external/+new_kleaf_local_repository+stg/$name"; do
        [[ -x $candidate ]] && { realpath -e "$candidate"; return 0; }
    done
    return 1
}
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

# Resolve or build STG tools only for explicitly requested diagnostics.
if [[ -n ${STG:-} ]]; then
    stg=$(realpath -e "$STG") || die "Biner STG tidak ditemukan: $STG"
else
    stg=$(find_tool stg) || stg=""
fi
if [[ -n ${STGDIFF:-} ]]; then
    diffbin=$(realpath -e "$STGDIFF") || die "Biner STGDIFF tidak ditemukan: $STGDIFF"
else
    diffbin=$(find_tool stgdiff) || diffbin=""
fi
if [[ -z $stg || -z $diffbin ]]; then
    echo "Membangun @stg//:stg dan @stg//:stgdiff..."
    (cd "$WS" && "$PROFILE/tools/build/build-minimal.sh" stg)
    [[ -n $stg ]] || stg=$(find_tool stg) || die "Biner STG tidak ditemukan setelah build"
    [[ -n $diffbin ]] || diffbin=$(find_tool stgdiff) || die "Biner STGDIFF tidak ditemukan setelah build"
fi
[[ -x $stg ]] || die "Biner STG tidak dapat dieksekusi: $stg"
[[ -x $diffbin ]] || die "Biner STGDIFF tidak dapat dieksekusi: $diffbin"
if [[ $mode == local ]]; then
    export STG="$stg" STGDIFF="$diffbin"
    args=(--lab "$lab" --work "$work" --single-boot-dir "$mods"
          --local --with-stg --report "$report/report.json")
    [[ -z $previous ]] || args+=(--previous-stg "$previous")
    exec python3 -B "$PROFILE/tools/audit/verify-m5.py" "${args[@]}"
fi
(
    cd "$lab/gki/cache/last_build/common"
    mapfile -t modules < <(sed 's/\.o$/.ko/' modules.order)
    "$stg" --files '*.h' --output "$report/full.stg" --elf "$work/out/vmlinux" "${modules[@]}"
    "$stg" --symbols ":$lab/bazel-bin/common/kernel_aarch64_kmi_symbol_list/abi_symbollist" \
        --stg "$report/full.stg" --output "$report/m4.stg"
)
rc=0
"$diffbin" --stg "$reference" "$report/m4.stg" --format short -o "$report/short.txt" || rc=$?
[[ $rc == 0 || $rc == 4 ]] || exit "$rc"
python3 -B "$PROFILE/tools/audit/verify-m5.py" --lab "$lab" --work "$work" --single-boot-dir "$mods" \
    --provisional "$reference" --local-stg "$report/m4.stg" --report "$report/report.json"
exit "$rc"
