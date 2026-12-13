#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Compare the M4 relink with a provisional Gerrit ABI without changing any build.
set -euo pipefail
source "$(dirname "$0")/../profile.env"
[[ $# == 4 ]] || die "Gunakan LAB_M3 WORK_M4 STG_PS6 LAPORAN_BARU"
lab=$(realpath "$1")
work=$(realpath "$2")
ps6=$(realpath "$3")
report=$(realpath -m "$4")
[[ $report != "$WS/"* && $report != "$work/"* && $report != "$lab/"* ]] || die "Pisahkan laporan"
echo "f0498e2f97d950ad30931896a57de0df2d85c55fa701c2055029419f682cb072  $ps6" | sha256sum -c -
mkdir "$report"
verify_full_modules "$lab/$TREE"
mods="$work/stage/rd/lib/modules"
root="$PROFILE/../.."
export PATH="$WS/prebuilts/clang/host/linux-x86/clang-r596125/bin:$PATH:$lab/bazel-out/k8-opt-exec/bin/build/kernel/hermetic-tools"
stg=$(realpath "${STG:?Berikan biner stg dari Kleaf}")
diffbin=$(realpath "${STGDIFF:?Berikan biner stgdiff dari Kleaf}")
python3 -B "$root/tools/check-private-structs.py" --kver 7.3 --ws "$lab" | tee "$report/private.txt"
python3 -B "$root/tools/scan-cfi-tracepoints.py" --vmlinux "$work/out/vmlinux" \
    --modules "$mods" --verbose > "$report/cfi.txt"
tail -1 "$report/cfi.txt"
grep -q '^OK ' "$report/cfi.txt" || die "Tidak ada pasangan KCFI"
if grep -q '^SKIP ' "$report/cfi.txt"; then die "Pemindaian tidak lengkap"; fi
(
    cd "$lab/gki/cache/last_build/common"
    mapfile -t modules < <(sed 's/\.o$/.ko/' modules.order)
    "$stg" --files '*.h' --output "$report/full.stg" --elf "$work/out/vmlinux" "${modules[@]}"
    "$stg" --symbols ":$lab/bazel-bin/common/kernel_aarch64_kmi_symbol_list/abi_symbollist" \
        --stg "$report/full.stg" --output "$report/m4.stg"
)
rc=0
"$diffbin" --stg "$ps6" "$report/m4.stg" --format short -o "$report/short.txt" || rc=$?
[[ $rc == 0 || $rc == 4 ]] || exit "$rc"
python3 -B "$PROFILE/tools/verify-m5.py" --lab "$lab" --work "$work" --single-boot-dir "$mods" \
    --provisional "$ps6" --local-stg "$report/m4.stg" --report "$report/report.json"
exit "$rc"
