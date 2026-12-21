#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Uji Rust Binder dan tujuh modul setelah check-scheduler.sh --m2.
set -euo pipefail
source "$(dirname -- "$0")/../../profile.env"
[[ $# == 1 ]] || die "Pemakaian: check-binder.sh SALINAN_FULL"
LAB=$(realpath "$1")
export LAB
export M2="$LAB/out"
[[ -f $M2/scheduler.symbols && ! -L $M2 && ! -L $M2/binder-modules ]] || die "Jalankan check-scheduler.sh --m2 dahulu"
verify_full_common "$LAB"
cmp "$PROFILE/full.lock" "$LAB/full.lock"
verify_full_modules "$LAB/$TREE"
base="$LAB/$TREE"
obj="$M2/binder-modules"
mkdir -p "$obj"
mods=(task_turbo vip_engine hiber trans_sched mtk_vcodec_sys_api videogo mtk_game)
declare -A sources
for mod in "${mods[@]}"; do
    dir="$obj/$mod"
    mkdir -p "$dir"
    case "$mod" in
        task_turbo|vip_engine) src=drivers/misc/mediatek/task_turbo ;;
        trans_sched) src=drivers/misc/mediatek/sched ;;
        hiber) src=drivers/misc/hiber ;;
        mtk_vcodec_sys_api) src=drivers/media/platform/mtk-vcodec ;;
        videogo) src=drivers/misc/mediatek/videogo ;;
        mtk_game) src=drivers/misc/mediatek/performance/game ;;
    esac
    echo "obj-m += $mod.o" > "$dir/Kbuild"
    if [[ $mod == hiber ]]; then
        echo 'hiber-y := tran_hiber.o hiber_help.o tran_netfilter.o' >> "$dir/Kbuild"
    elif [[ $mod == trans_sched ]]; then
        echo 'trans_sched-y := trans/ux.o' >> "$dir/Kbuild"
        echo 'ccflags-y += -DCONFIG_TRAN_SCHED_INTERFACE=1' >> "$dir/Kbuild"
    fi
    if [[ $mod == videogo || $mod == mtk_game ]]; then
        cp "$OUT/m2/rules/$mod/Kbuild" "$dir/Kbuild"
        cp "$OUT/m2/obj/$mod/ddk_modinfo.c" "$dir/"
        execroot=$(realpath "$MGK_WS/bazel-ws")
        for flags in "$OUT/m2/obj/$mod/"*flags; do
            sed "s|$execroot/|$LAB/|g" "$flags" > "$dir/${flags##*/}"
        done
    else
        echo 'ccflags-y += -I$(src) @$(obj)/scheduler.cflags' >> "$dir/Kbuild"
        cp "$M2/obj/scheduler/scheduler.cflags" "$dir/"
    fi
    echo 'ccflags-y += -DCONFIG_MTK_TASK_TURBO_MODULE=1 -DCONFIG_MTK_VIP_ENGINE_MODULE=1' >> "$dir/Kbuild"
    sources[$mod]="$base/$src"
done
cd "$MGK_WS"
cd -P bazel-ws
set +u
export KLEAF_RESTORE_OUT_DIR_CMD='export COMMON_OUT_DIR="$M2"; export OUT_DIR="$M2/common"; kleaf_internal_eval_ldflags; kleaf_internal_eval_rust_flags; kleaf_internal_eval_root_kconfig'
source "$MGK_WS/bazel-bin/$TREE/$MGK.user_modules_prepare/$MGK.user_modules_prepare_setup.sh"
build=(make -C "$LAB/common" O="$OUT_DIR" -j"$JOBS" ${TOOL_ARGS})
grep -qx CONFIG_ANDROID_BINDER_IPC_RUST=y "$OUT_DIR/.config" || die "Rust Binder nonaktif"
"${build[@]}" drivers/android/binder/
for mod in "${mods[@]}"; do
    dir="$obj/$mod"
    "${build[@]}" ROOT_DIR="$LAB" M="${sources[$mod]}" MO="$dir" "kbuild-file=$dir/Kbuild" \
        KCFLAGS=-Wno-error=missing-prototypes modules.order
done
nm="$WS/prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-nm"
binder="$OUT_DIR/drivers/android/binder"
"$nm" "$binder/rust_binder_main.o" > "$obj/rust.symbols"
"$nm" "$binder/rust_binder_hooks.o" > "$obj/hooks.symbols"
for mod in "${mods[@]}"; do
    "$nm" "$obj/$mod/$mod.o" > "$obj/$mod.symbols"
done
require_symbol() {
    grep -Eq " $2 $3$" "$obj/$1.symbols" || die "$1 tidak memiliki $2 $3"
}
check_hook() {
    local hook=__tracepoint_android_vh_rust_binder_$1 mod
    local bridge=rust_do_trace_android_vh_rust_binder_$1
    shift
    require_symbol rust U "$hook"
    require_symbol rust U "$bridge"
    require_symbol hooks T "$bridge"
    require_symbol hooks D "$hook"
    require_symbol hooks r "__export_symbol_$hook"
    for mod in "$@"; do require_symbol "$mod" U "$hook"; done
    echo "$hook OK ($*)"
}
check_hook set_priority
check_hook restore_priority
check_hook inherit_priority task_turbo vip_engine
check_hook release_priority task_turbo vip_engine
check_hook oneway trans_sched
for hook in trans reply alloc pending; do check_hook "$hook" hiber; done
if grep -Eq ' (rb_vendor_|__tracepoint_android_vh_rust_binder_transaction_init$)' \
        "$obj"/{hooks,rust,task_turbo,vip_engine}.symbols; then
    die "Jembatan Binder lama masih aktif"
fi
require_symbol rust T rust_binder_scan_pending
require_symbol hooks r __export_symbol_rust_binder_scan_pending
require_symbol hiber U rust_binder_scan_pending
python3 -B - "$PROFILE/tools/build/verify-full.py" "$binder/rust_binder_hooks.o" "$obj" <<'PYCFI'
from pathlib import Path
import runpy
import sys

audit = runpy.run_path(sys.argv[1])
probes = audit["binder_probes"]()
files = {name: Path(sys.argv[3]) / Path(name).stem / Path(name).with_suffix(".o")
         for name in probes}
hashes = audit["check_probe_hashes"](sys.argv[2], files, probes)
print("KCFI Binder", hashes)
PYCFI
check_vip() {
    require_symbol vip_engine r "__export_symbol_$2"
    require_symbol "$1" U "$2"
    echo "$1 memakai $2"
}
check_vip videogo enforce_ct_to_vip
check_vip mtk_game vip_loom_select_cfg_apply
check_vip mtk_vcodec_sys_api set_task_priority
if grep -Eq '^CONFIG_MTK_SCHED_FAST_LOAD_TRACKING=[ym]$' "$OUT_DIR/.config"; then
    check_vip mtk_game vip_loom_flt_cfg_apply
fi
