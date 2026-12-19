#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Uji Rust Binder dan enam modul setelah check-scheduler.sh --m2.
set -euo pipefail
source "$(dirname -- "$0")/../../profile.env"
[[ $# == 1 ]] || die "Pemakaian: check-binder.sh SALINAN_FULL"
LAB=$(realpath "$1")
export LAB
export M2="$LAB/out"
[[ -f $M2/scheduler.symbols && ! -L $M2 && ! -L $M2/binder-modules ]] || die "Jalankan check-scheduler.sh --m2 dahulu"
(cd "$PROFILE/patches/common-7.3" && sha256sum -c "$LAB/SHA256SUMS")
[[ $(git -C "$LAB/common" rev-parse HEAD) == $(git -C common rev-parse HEAD) ]] ||
    die "Pin common berbeda"
git -C "$LAB/common" diff --quiet || die "Sumber common berubah"
cmp "$PROFILE/full.lock" "$LAB/full.lock"
verify_full_modules "$LAB/$TREE"
base="$LAB/$TREE"
obj="$M2/binder-modules"
mkdir -p "$obj"
mods=(task_turbo vip_engine hiber mtk_vcodec_sys_api videogo mtk_game)
declare -A sources
for mod in "${mods[@]}"; do
    dir="$obj/$mod"
    mkdir -p "$dir"
    case "$mod" in
        task_turbo|vip_engine) src=drivers/misc/mediatek/task_turbo ;;
        hiber) src=drivers/misc/hiber ;;
        mtk_vcodec_sys_api) src=drivers/media/platform/mtk-vcodec ;;
        videogo) src=drivers/misc/mediatek/videogo ;;
        mtk_game) src=drivers/misc/mediatek/performance/game ;;
    esac
    echo "obj-m += $mod.o" > "$dir/Kbuild"
    if [[ $mod == hiber ]]; then
        echo 'hiber-y := tran_hiber.o hiber_help.o tran_netfilter.o' >> "$dir/Kbuild"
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
    local hook=__tracepoint_android_vh_rust_binder_$1 bridge=rb_vendor_$2 mod
    shift 2
    require_symbol rust U "$bridge"
    require_symbol hooks T "$bridge"
    require_symbol hooks D "$hook"
    require_symbol hooks r "__export_symbol_$hook"
    for mod in "$@"; do require_symbol "$mod" U "$hook"; done
    echo "$hook OK ($*)"
}
check_hook transaction_init init task_turbo
check_hook oneway oneway
check_hook set_priority set task_turbo vip_engine
check_hook restore_priority restore task_turbo vip_engine
for hook in trans reply alloc pending; do check_hook "$hook" "$hook" hiber; done
require_symbol rust T rust_binder_scan_pending
require_symbol hooks r __export_symbol_rust_binder_scan_pending
require_symbol hiber U rust_binder_scan_pending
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
