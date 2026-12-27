#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Periksa hook Rust Binder dan tujuh modul pemakainya pada hasil build.
set -euo pipefail
source "$(dirname "$0")/../../tools/common.sh"
[[ $# == 1 ]] || die "Pemakaian: check-binder.sh LAB"
LAB=$(realpath "$1")
verify_lab "$LAB"
modules="$LAB/modules/obj"
config="$LAB/kernel/.config"
binder="$LAB/kernel/drivers/android/binder"
obj=$(mktemp -d "$TMPDIR/binder.XXXXXXXX")
trap 'rm -rf -- "$obj"' EXIT
grep -qx CONFIG_ANDROID_BINDER_IPC_RUST=y "$config" || die "Rust Binder nonaktif"
llvm-nm "$binder/rust_binder_main.o" > "$obj/rust.symbols"
llvm-nm "$binder/rust_binder_hooks.o" > "$obj/hooks.symbols"
declare -A objects
for mod in task_turbo vip_engine hiber trans_sched mtk-vcodec-sys-api videogo mtk_game; do
    mapfile -t found < <(grep -E "/$mod\.o$" "$modules/modules.order")
    (( ${#found[@]} == 1 )) || die "Objek $mod tidak tunggal"
    objects[$mod]="$modules/${found[0]}"
    llvm-nm "${objects[$mod]}" > "$obj/$mod.symbols"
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
check_hook inherit_priority task_turbo vip_engine trans_sched
check_hook release_priority task_turbo vip_engine trans_sched
check_hook oneway trans_sched
for hook in trans reply alloc pending; do check_hook "$hook" hiber; done
if grep -Eq ' (rb_vendor_|__tracepoint_android_vh_rust_binder_transaction_init$)' \
        "$obj"/{hooks,rust,task_turbo,vip_engine}.symbols; then
    die "Jembatan Binder lama masih aktif"
fi
require_symbol rust T rust_binder_scan_pending
require_symbol hooks r __export_symbol_rust_binder_scan_pending
require_symbol hiber U rust_binder_scan_pending
python3 -B - "$PROFILE/tools" "$binder/rust_binder_hooks.o" \
    task_turbo.ko="${objects[task_turbo]}" vip_engine.ko="${objects[vip_engine]}" \
    hiber.ko="${objects[hiber]}" trans_sched.ko="${objects[trans_sched]}" <<'PYCFI'
import sys

sys.path.insert(0, sys.argv[1])
from verify.modules import binder_probes, check_probe_hashes

files = dict(arg.split("=", 1) for arg in sys.argv[3:])
hashes = check_probe_hashes(sys.argv[2], files, binder_probes())
print("KCFI Binder", hashes)
PYCFI
check_vip() {
    require_symbol vip_engine r "__export_symbol_$2"
    require_symbol "$1" U "$2"
    echo "$1 memakai $2"
}
check_vip videogo enforce_ct_to_vip
check_vip mtk_game vip_loom_select_cfg_apply
check_vip mtk-vcodec-sys-api set_task_priority
if grep -Eq '^CONFIG_MTK_SCHED_FAST_LOAD_TRACKING=[ym]$' "$LAB/mgk/.config"; then
    check_vip mtk_game vip_loom_flt_cfg_apply
fi
