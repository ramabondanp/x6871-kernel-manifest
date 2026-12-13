#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Uji objek integrasi dengan aturan DDK yang telah dibangkitkan di M2.
set -euo pipefail
source "$(dirname -- "$0")/profile.env"
[[ $# == 1 ]] || die "Pemakaian: check-scheduler.sh SALINAN_FULL"
LAB=$(realpath "$1")
export LAB
export M2="$LAB/out"
[[ -f $LAB/revisions && ! -L $M2 && ! -L $LAB/common ]] || die "Salinan tidak valid"
(cd "$PROFILE/patches/common-7.3" && sha256sum -c "$LAB/SHA256SUMS")
(cd "$PROFILE/patches/modules-7.3" && sha256sum -c "$LAB/MODULES.SHA256")
for tree in common "$TREE"; do
    [[ $(git -C "$LAB/$tree" rev-parse HEAD) == $(git -C "$tree" rev-parse HEAD) ]] || die "Pin $tree berbeda"
done
expected=$(sed -n 's/^tree=//p' "$PROFILE/patches/modules-7.3/full.lock")
[[ $(git -C "$LAB/$TREE" write-tree) == "$expected" ]] || die "Indeks modul berubah"
git -C "$LAB/$TREE" diff --quiet || die "Sumber modul berubah"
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
nm="$WS/prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-nm"
sched="$M2/common/kernel/sched"
"$nm" --defined-only "$sched"/{core,build_policy,vendor_hooks}.o > "$M2/providers"
"$nm" -u "$sched/fair.o" > "$M2/fair-imports"
for mod in scheduler cpufreq_sugov_ext mtk_core_ctl; do
    "$nm" "$M2/obj/$mod/$mod.o" > "$M2/$mod.symbols"
done
symbol() {
    grep -Eq "[[:space:]]$2 $3$" "$M2/$1" || die "$1 tidak memuat $3 ($2)"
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
echo "M3.1: dua static key dan tiga hook cocok pada objek MGK"
"$nm" "$sched/build_policy.o" > "$M2/policy.symbols"
tp=__tracepoint_android_vh_sched_pelt_multiplier
symbol providers D "$tp"
symbol providers r "__export_symbol_$tp"
symbol policy.symbols U "$tp"
symbol scheduler.symbols U "$tp"
symbol scheduler.symbols T mtk_sched_pelt_multiplier
echo "M3.2: titik panggil dan konsumen notifier PELT tersedia"
