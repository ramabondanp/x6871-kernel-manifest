#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Uji objek Task Turbo non-Binder setelah check-scheduler.sh --m2.
set -euo pipefail
source "$(dirname -- "$0")/../../profile.env"
[[ $# == 1 ]] || die "Pemakaian: check-task-turbo.sh SALINAN_FULL"
LAB=$(realpath "$1")
export LAB
export M2="$LAB/out"
[[ -f $M2/scheduler.symbols && ! -L $M2 && ! -L $M2/turbo ]] || die "Jalankan check-scheduler.sh --m2 dahulu"
verify_full_common "$LAB"
cmp "$PROFILE/full.lock" "$LAB/full.lock"
verify_full_modules "$LAB/$TREE"
src="$LAB/$TREE/drivers/misc/mediatek/task_turbo"
obj="$M2/turbo"
mkdir -p "$obj"
cat > "$obj/Kbuild" <<'KBUILD'
obj-m += task_turbo.o
CFLAGS_task_turbo.o += -I$(src) @$(obj)/scheduler.cflags
KBUILD
cp "$M2/obj/scheduler/scheduler.cflags" "$obj/"
cd "$MGK_WS"
cd -P bazel-ws
set +u
export KLEAF_RESTORE_OUT_DIR_CMD='export COMMON_OUT_DIR="$M2"; export OUT_DIR="$M2/common"; kleaf_internal_eval_ldflags; kleaf_internal_eval_rust_flags; kleaf_internal_eval_root_kconfig'
source "$MGK_WS/bazel-bin/$TREE/$MGK.user_modules_prepare/$MGK.user_modules_prepare_setup.sh"
build=(make -C "$LAB/common" O="$OUT_DIR" -j"$JOBS" ${TOOL_ARGS})
"${build[@]}" fs/exec.o kernel/{sched/{build_policy,vendor_hooks},cgroup/cgroup,futex/core,locking/rwsem}.o drivers/android/vendor_hooks.o
"${build[@]}" ROOT_DIR="$LAB" M="$src" MO="$obj" "kbuild-file=$obj/Kbuild" \
    modules.order
nm="$WS/prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-nm"
"$nm" -u "$obj/task_turbo.o" > "$obj/imports"
check_hook() {
    local hook=__tracepoint_android_$1
    "$nm" --defined-only "$OUT_DIR/$2.o" > "$obj/$1.exports"
    "$nm" -u "$OUT_DIR/$3.o" > "$obj/$1.calls"
    echo "Periksa $hook"
    grep -Eq " D $hook$" "$obj/$1.exports"
    grep -Eq " r __export_symbol_$hook$" "$obj/$1.exports"
    grep -Eq " U $hook$" "$obj/$1.calls"
    grep -Eq " U $hook$" "$obj/imports"
    echo "$hook OK"
}
check_hook rvh_set_user_nice kernel/sched/vendor_hooks kernel/sched/build_policy
check_hook rvh_set_task_comm kernel/sched/vendor_hooks fs/exec
check_hook vh_alter_futex_plist_add drivers/android/vendor_hooks kernel/futex/core
check_hook vh_alter_rwsem_list_add drivers/android/vendor_hooks kernel/locking/rwsem

# Migrasi cgroup memakai tracepoint upstream yang dicari lewat namanya.
"$nm" --defined-only "$OUT_DIR/kernel/cgroup/cgroup.o" > "$obj/cgroup.symbols"
grep -Eq " [Dd] __tracepoint_cgroup_attach_task$" "$obj/cgroup.symbols"
grep -Eq " U for_each_kernel_tracepoint$" "$obj/imports"
"${nm%/*}/llvm-objcopy" --strip-debug "$obj/task_turbo.o" "$obj/task_turbo.nodebug"
"${nm%/*}/llvm-strings" -a "$obj/task_turbo.nodebug" > "$obj/strings"
grep -Fxq cgroup_attach_task "$obj/strings"
echo "Tracepoint cgroup_attach_task OK"

# Cocokkan ukuran dan offset struct privat yang dipakai oleh callback.
dwarf="${nm%/*}/llvm-dwarfdump"
waiter_layout() {
    "$dwarf" --name=rwsem_waiter --show-children "$1" |
        grep -E 'DW_AT_(name|byte_size|data_member_location)[[:space:]]'
}
waiter_layout "$OUT_DIR/kernel/locking/rwsem.o" > "$obj/kernel.layout"
waiter_layout "$obj/task_turbo.o" > "$obj/module.layout"
grep -q DW_AT_byte_size "$obj/kernel.layout"
grep -q DW_AT_data_member_location "$obj/kernel.layout"
diff -u "$obj/kernel.layout" "$obj/module.layout"
echo "Layout rwsem_waiter cocok"
