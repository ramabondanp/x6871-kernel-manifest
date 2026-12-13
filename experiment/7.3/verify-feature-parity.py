#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Inventaris awal M3.0. Baca objek dan ekspor, tanpa menyimpulkan runtime."""
import hashlib
import json
import subprocess
from pathlib import Path

HOOKS = {
    "scheduler": "rvh_cpu_util_cfs_boost rvh_find_new_ilb rvh_replace_next_task_fair vh_sched_pelt_multiplier",
    "task_turbo": "rvh_set_task_comm rvh_set_user_nice vh_alter_futex_plist_add vh_cgroup_set_task vh_binder_transaction_init",
    "task_turbo,vip_engine": "vh_binder_restore_priority vh_binder_set_priority",
    "hiber": "vh_binder_alloc_new_buf_locked vh_binder_preset vh_binder_reply vh_binder_trans",
}
KEYS = {"__scx_switched_all": "cpufreq_sugov_ext", "__sched_proxy_exec": "scheduler"}


def inventory(imports, exports):
    targets = {"__tracepoint_android_" + name: owner
               for owner, names in HOOKS.items() for name in names.split()}
    targets.update(KEYS)
    consumers = {}
    for line in imports.splitlines():
        obj, kind, name = line.rsplit(None, 2)
        if kind == "U" and (name.startswith("__tracepoint_android_") or name in KEYS):
            consumers.setdefault(name, set()).add(obj.rstrip(":"))
    return {name: dict(reference=targets.get(name), minimal=sorted(consumers.get(name, ())),
                       stock_export=name in exports)
            for name in sorted(targets.keys() | consumers.keys())}


def main():
    ws = Path.cwd()
    out = ws / "out_bazel_7.3"
    obj = out / "m2/obj"
    nm = ws / "prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-nm"
    order = (obj / "modules.order").read_text().splitlines()
    if not order or len(order) != len(set(order)):
        raise SystemExit("modules.order kosong atau berulang")
    imports = subprocess.check_output([nm, "-A", "-u", *order], cwd=obj, text=True)
    symvers = ws / "bazel-bin/common/kernel_aarch64/Module.symvers"
    exports = {line.split()[1] for line in symvers.read_text().splitlines()}
    symbols = inventory(imports, exports)
    modules = {Path(name).stem for name in order}
    configs = (out / "m2/common/.config").read_text().splitlines()
    report = {
        "objects": order,
        "stock_symvers_sha256": hashlib.sha256(symvers.read_bytes()).hexdigest(),
        "symbols": symbols,
        "optional_modules": {name: name in modules for name in
                             ("hiber", "vip_engine", "task_turbo", "mtk-vcodec-sys-api")},
        "config": [line for line in configs if line.startswith(("CONFIG_", "# CONFIG_"))],
        "not_checked": ["runtime", "ioctl", "layout", "registration", "full", "modpost"],
    }
    print(json.dumps(report, indent=2))
    missing = [k for k, v in symbols.items() if v["minimal"] and not v["stock_export"]]
    if not any(k.startswith("__tracepoint_android_") and v["minimal"] for k, v in symbols.items()):
        raise SystemExit("Tidak ada impor tracepoint Android")
    if set(missing) - KEYS.keys():
        raise SystemExit(f"Impor baru tanpa ekspor: {missing}")


if __name__ == "__main__":
    main()
