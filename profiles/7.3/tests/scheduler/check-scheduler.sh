#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Periksa hook scheduler dan DVFS pada hasil build tanpa kompilasi ulang.
set -euo pipefail
source "$(dirname -- "$0")/../../profile.env"
[[ $# == 1 ]] || die "Pemakaian: check-scheduler.sh LAB"
LAB=$(realpath "$1")
exec 8>>"$LAB/.full.lock"
flock 8
verify_lab "$LAB"
out="$LAB/modules"
sched="$LAB/kernel/kernel/sched"
mods=(scheduler cpufreq_sugov_ext mtk_core_ctl)
[[ $out/abi.json -nt $LAB/revisions && -s $out/cfi.txt ]] ||
    die "Jalankan audit modul pada revisi ini dahulu"
python3 - "$out/abi.json" "$LAB/gki/include/config/kernel.release" <<'PYTHON'
import json
import sys
from pathlib import Path

audit = json.loads(Path(sys.argv[1]).read_text())
if audit["errors"] or audit["release"] != Path(sys.argv[2]).read_text().strip():
    sys.exit("Audit modul gagal atau rilis GKI berbeda")
PYTHON
grep -Eq '^pairs checked: [1-9][0-9]*, .*mismatches: 0$' "$out/cfi.txt" ||
    die "Pemeriksaan CFI tidak lengkap"
report=$(mktemp -d "$TMPDIR/sched.XXXXXXXX")
trap 'rm -rf -- "$report"' EXIT
for mod in "${mods[@]}" mediatek-cpufreq-hw; do
    grep -Fxq "$mod.ko" "$out/runtime.txt" || die "$mod tidak ada dalam runtime"
    hash=$(cd "$out/device" && sha256sum "$mod.ko")
    grep -Fxq "$hash" "$out/modules.sha256" || die "SHA $mod berbeda dari audit"
    llvm-nm "$out/device/$mod.ko" > "$report/$mod.symbols"
done
llvm-nm --defined-only "$sched"/{core,build_policy,vendor_hooks}.o > "$report/providers"
llvm-nm -u "$sched/fair.o" > "$report/fair-imports"
symbol() {
    grep -Eq "[[:space:]]$2 $3$" "$report/$1" || die "$1 tidak memuat $3 ($2)"
}
symbol providers '[BD]' __scx_switched_all
symbol providers T task_is_blocked
for key in __scx_switched_all task_is_blocked; do
    symbol providers r "__export_symbol_$key"
done
for key in __balance_callbacks raw_spin_rq_lock_nested; do
    symbol providers r "__export_symbol_$key"
    symbol scheduler.symbols U "$key"
done
symbol scheduler.symbols U task_is_blocked
symbol cpufreq_sugov_ext.symbols U __scx_switched_all
for hook in find_new_ilb replace_next_task_fair cpu_util_cfs_boost; do
    tp=__tracepoint_android_rvh_$hook
    symbol providers D "$tp"
    symbol providers r "__export_symbol_$tp"
    symbol fair-imports U "$tp"
    symbol scheduler.symbols U "$tp"
done
symbol scheduler.symbols T vip_replace_next_task_fair
symbol scheduler.symbols T hook_rvh_find_new_ilb
symbol scheduler.symbols U hook_cpu_util_cfs_boost
symbol cpufreq_sugov_ext.symbols T hook_cpu_util_cfs_boost
echo "M3.1: static key, task_is_blocked dan tiga hook cocok"
llvm-nm "$sched/build_policy.o" > "$report/policy.symbols"
tp=__tracepoint_android_vh_sched_pelt_multiplier
symbol providers D "$tp"
symbol providers r "__export_symbol_$tp"
symbol policy.symbols U "$tp"
symbol scheduler.symbols U "$tp"
symbol scheduler.symbols T mtk_sched_pelt_multiplier
echo "M3.2: titik panggil dan konsumen notifier PELT tersedia"
symbol scheduler.symbols T mtk_hook_after_enqueue_task
symbol scheduler.symbols U mtk_cpu_util_next
symbol cpufreq_sugov_ext.symbols T mtk_cpu_util_next
symbol cpufreq_sugov_ext.symbols U cpufreq_driver_fast_switch
symbol mediatek-cpufreq-hw.symbols U cpufreq_register_driver
python3 -B "$PROFILE/tools/audit/check-rq-layout.py" "$LAB"
echo "D9: simbol enqueue, EAS+, CPUFreq dan layout rq cocok"
