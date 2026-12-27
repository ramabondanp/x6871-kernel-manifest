#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Periksa hook Task Turbo di luar Binder pada hasil build.
set -euo pipefail
source "$(dirname "$0")/../../tools/common.sh"
[[ $# == 1 ]] || die "Pemakaian: check-task-turbo.sh LAB"
LAB=$(realpath "$1")
verify_lab "$LAB"
kernel="$LAB/kernel"
module="$LAB/modules/obj/task_turbo/task_turbo.o"
obj=$(mktemp -d "$TMPDIR/turbo.XXXXXXXX")
trap 'rm -rf -- "$obj"' EXIT
llvm-nm -u "$module" > "$obj/imports"
check_hook() {
    local hook=__tracepoint_android_$1
    llvm-nm --defined-only "$kernel/$2.o" > "$obj/$1.exports"
    llvm-nm -u "$kernel/$3.o" > "$obj/$1.calls"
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
llvm-nm --defined-only "$kernel/kernel/cgroup/cgroup.o" > "$obj/cgroup.symbols"
grep -Eq " [Dd] __tracepoint_cgroup_attach_task$" "$obj/cgroup.symbols"
grep -Eq " U for_each_kernel_tracepoint$" "$obj/imports"
llvm-objcopy --strip-debug "$module" "$obj/task_turbo.nodebug"
llvm-strings -a "$obj/task_turbo.nodebug" > "$obj/strings"
grep -Fxq cgroup_attach_task "$obj/strings"
echo "Tracepoint cgroup_attach_task OK"

# Cocokkan ukuran dan offset struct privat yang dipakai oleh callback.
waiter_layout() {
    llvm-dwarfdump --name=rwsem_waiter --show-children "$1" |
        grep -E 'DW_AT_(name|byte_size|data_member_location)[[:space:]]'
}
waiter_layout "$kernel/kernel/locking/rwsem.o" > "$obj/kernel.layout"
waiter_layout "$module" > "$obj/module.layout"
grep -q DW_AT_byte_size "$obj/kernel.layout"
grep -q DW_AT_data_member_location "$obj/kernel.layout"
diff -u "$obj/kernel.layout" "$obj/module.layout"
echo "Layout rwsem_waiter cocok"
