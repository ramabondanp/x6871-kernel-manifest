#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Periksa hasil full tanpa kompilasi. --m2 membangun objek diagnosis terpisah.
set -euo pipefail
source "$(dirname -- "$0")/../../profile.env"
mode=full
if [[ ${1:-} == --m2 ]]; then
    mode=m2
    shift
fi
[[ $# == 1 ]] || die "Pemakaian: check-scheduler.sh [--m2] SALINAN_FULL"
LAB=$(realpath "$1")
export LAB
[[ $LAB != "$WS" && $LAB != "$WS/"* && -f $LAB/revisions &&
   -d $LAB/common/.git && ! -L $LAB/common ]] || die "Salinan tidak valid"
exec 8>>"$LAB/.full.lock"
flock 8
git -C "$LAB/common" diff --quiet || die "Sumber common berubah"
(cd "$PROFILE/patches/common-7.3" && sha256sum -c "$LAB/SHA256SUMS")
[[ $(git -C "$LAB/common" rev-parse HEAD) == $(git -C common rev-parse HEAD) ]] ||
    die "Pin common berbeda"
cmp "$PROFILE/full.lock" "$LAB/full.lock"
verify_full_modules "$LAB/$TREE"

build_m2() {
    export M2="$LAB/out"
    [[ ! -L $M2 ]] || die "Output M2 tidak valid"
    mkdir -p "$M2"/{rules,src,obj}
    : > "$M2/rules/Kbuild"
    execroot=$(realpath "$MGK_WS/bazel-ws")
    for mod in scheduler cpufreq_sugov_ext mtk_core_ctl; do
        src=$(realpath "$OUT/m2/src/$mod")
        [[ $src == "$WS/$TREE/"* ]] || die "Sumber $mod tidak sesuai"
        target="$LAB/${src#"$WS/"}"
        if [[ ! -L $M2/src/$mod ]]; then
            ln -s "$target" "$M2/src/$mod"
        fi
        [[ $M2/src/$mod -ef $target ]] || die "Target $mod berbeda"
        echo "obj-m += $mod/" >> "$M2/rules/Kbuild"
        cp -r "$OUT/m2/rules/$mod" "$M2/rules/"
        mkdir -p "$M2/obj/$mod"
        cp "$OUT/m2/obj/$mod/ddk_modinfo.c" "$M2/obj/$mod/"
        for arg in "$OUT/m2/obj/$mod/"*flags; do
            sed "s|$execroot/|$LAB/|g" "$arg" > "$M2/obj/$mod/${arg##*/}"
        done
    done
    cd "$MGK_WS"
    cd -P bazel-ws
    set +u
    export KLEAF_RESTORE_OUT_DIR_CMD='export COMMON_OUT_DIR="$M2"; export OUT_DIR="$M2/common"; kleaf_internal_eval_ldflags; kleaf_internal_eval_rust_flags; kleaf_internal_eval_root_kconfig'
    source "$MGK_WS/bazel-bin/$TREE/$MGK.user_modules_prepare/$MGK.user_modules_prepare_setup.sh"
    build=(make -C "$LAB/common" O="$OUT_DIR" -j"$JOBS" ${TOOL_ARGS})
    "${build[@]}" kernel/sched/{core,fair,build_policy,vendor_hooks}.o
    "${build[@]}" ROOT_DIR="$LAB" M="$M2/src" MO="$M2/obj" \
        "kbuild-file=$M2/rules/\$(obj)/Kbuild" KCFLAGS=-Wno-error=missing-prototypes modules.order
    set -u
}

nm="$WS/prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-nm"
mods=(scheduler cpufreq_sugov_ext mtk_core_ctl)
if [[ $mode == m2 ]]; then
    build_m2
    report="$M2"
    sched="$M2/common/kernel/sched"
    for mod in "${mods[@]}"; do
        "$nm" "$M2/obj/$mod/$mod.o" > "$report/$mod.symbols"
    done
else
    M2="$LAB/out_bazel_7.3/m2"
    gki="$LAB/gki/cache/last_build/common"
    sched="$gki/kernel/sched"
    [[ $M2/abi.json -nt $LAB/revisions && -s $M2/cfi.txt ]] ||
        die "Jalankan audit full pada revisi ini dahulu"
    python3 - "$M2/abi.json" "$gki/include/config/kernel.release" <<'PYTHON'
import json
import sys
from pathlib import Path

audit = json.loads(Path(sys.argv[1]).read_text())
if audit["errors"] or audit["release"] != Path(sys.argv[2]).read_text().strip():
    sys.exit("Audit full gagal atau rilis GKI berbeda")
PYTHON
    grep -Eq '^pairs checked: [1-9][0-9]*, .*mismatches: 0$' "$M2/cfi.txt" ||
        die "Pemeriksaan CFI full tidak lengkap"
    report=$(mktemp -d "$TMPDIR/sched.XXXXXXXX")
    trap 'rm -rf -- "$report"' EXIT
    for mod in "${mods[@]}" mediatek-cpufreq-hw; do
        grep -Fxq "$mod.ko" "$M2/runtime.txt" || die "$mod tidak ada dalam runtime"
        hash=$(cd "$M2/device" && sha256sum "$mod.ko")
        grep -Fxq "$hash" "$M2/modules.sha256" || die "SHA $mod berbeda dari audit"
        "$nm" "$M2/device/$mod.ko" > "$report/$mod.symbols"
    done
fi
"$nm" --defined-only "$sched"/{core,build_policy,vendor_hooks}.o > "$report/providers"
"$nm" -u "$sched/fair.o" > "$report/fair-imports"
symbol() {
    grep -Eq "[[:space:]]$2 $3$" "$report/$1" || die "$1 tidak memuat $3 ($2)"
}
for key in __sched_proxy_exec __scx_switched_all; do
    symbol providers '[BD]' "$key"
    symbol providers r "__export_symbol_$key"
done
for key in __balance_callbacks raw_spin_rq_lock_nested; do
    symbol providers r "__export_symbol_$key"
    symbol scheduler.symbols U "$key"
done
symbol scheduler.symbols U __sched_proxy_exec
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
echo "M3.1: dua static key dan tiga hook cocok pada objek $mode"
"$nm" "$sched/build_policy.o" > "$report/policy.symbols"
tp=__tracepoint_android_vh_sched_pelt_multiplier
symbol providers D "$tp"
symbol providers r "__export_symbol_$tp"
symbol policy.symbols U "$tp"
symbol scheduler.symbols U "$tp"
symbol scheduler.symbols T mtk_sched_pelt_multiplier
echo "M3.2: titik panggil dan konsumen notifier PELT tersedia"

if [[ $mode == full ]]; then
    symbol scheduler.symbols T mtk_hook_after_enqueue_task
    symbol scheduler.symbols U mtk_cpu_util_next
    symbol cpufreq_sugov_ext.symbols T mtk_cpu_util_next
    symbol cpufreq_sugov_ext.symbols U cpufreq_driver_fast_switch
    symbol mediatek-cpufreq-hw.symbols U cpufreq_register_driver
    python3 -B "$PROFILE/tools/abi/check-rq-layout.py" --full "$LAB"
    echo "D9: simbol enqueue, EAS+, CPUFreq dan layout rq cocok pada build full"
fi
