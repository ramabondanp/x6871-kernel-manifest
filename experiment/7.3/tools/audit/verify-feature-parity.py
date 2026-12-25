#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Inventaris M3.0 dan perbandingan statis dengan modul final M3.5."""
import argparse
import hashlib
import json
import runpy
import subprocess
from pathlib import Path

HOOKS = {
    "scheduler": "rvh_cpu_util_cfs_boost rvh_find_new_ilb rvh_replace_next_task_fair vh_sched_pelt_multiplier",
    "task_turbo": "rvh_set_task_comm rvh_set_user_nice vh_alter_futex_plist_add vh_binder_transaction_init",
    "task_turbo,vip_engine": "vh_binder_restore_priority vh_binder_set_priority",
    "hiber": "vh_binder_alloc_new_buf_locked vh_binder_preset vh_binder_reply vh_binder_trans",
}
KEYS = {
    "__scx_switched_all": "cpufreq_sugov_ext",
    "task_is_blocked": "scheduler",
    # Task Turbo mencari tracepoint cgroup_attach_task lewat namanya.
    "for_each_kernel_tracepoint": "task_turbo",
}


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


PREFIX = "__tracepoint_android_"
OPTIONAL = {"task_turbo", "vip_engine", "hiber", "mtk-vcodec-sys-api", "trans_sched"}
LINKS = {
    "__tracepoint_android_vh_rust_binder_oneway": ("trans_sched", "vmlinux"),
    "g_trans_sched_interface": ("trans_sched", "scheduler"),
    "set_task_priority": ("mtk-vcodec-sys-api", "vip_engine"),
    "enforce_ct_to_vip": ("videogo", "vip_engine"),
    "vip_loom_select_cfg_apply": ("mtk_game", "vip_engine"),
    "rust_binder_scan_pending": ("hiber", "vmlinux"),
    "android_task_vendor_data_size": ("scheduler", "vmlinux"),
}


def replacement(name):
    if name.startswith(PREFIX + "vh_binder_"):
        suffix = name.removeprefix(PREFIX + "vh_binder_")
        return PREFIX + "vh_rust_binder_" + {
            "set_priority": "inherit_priority", "restore_priority": "release_priority",
            "alloc_new_buf_locked": "alloc", "preset": "pending",
        }.get(suffix, suffix)
    return name


def pairs(symbols):
    return {(name, Path(obj).stem) for name, row in symbols.items() for obj in row["minimal"]}


def compare(symbols, imports, providers):
    old = pairs(symbols)
    actual = pairs(inventory(imports, providers))
    expected = {(replacement(name), owner)
                for name, row in inventory("", set()).items()
                # Rust initializes the per-transaction word directly.
                if name != PREFIX + "vh_binder_transaction_init"
                for owner in row["reference"].split(",")}
    errors = []
    for hook in ("transaction_init", "set_priority", "restore_priority"):
        name = PREFIX + "vh_rust_binder_" + hook
        for owner in ("task_turbo", "vip_engine"):
            if (name, owner) in actual:
                errors.append(f"{owner} masih mengimpor {name}")
    # C Binder hooks with a Rust replacement must not remain imported.
    legacy = {name for name in inventory("", set())
              if replacement(name) != name}
    for name, owner in sorted(actual):
        if name in legacy:
            errors.append(f"{owner} masih mengimpor {name}")
    for name, owner in sorted((expected | old) - actual):
        errors.append(f"{owner} tidak mengimpor {name}")
    for name in sorted({s for s, _ in actual}):
        if providers.get(name) != "vmlinux":
            errors.append(f"Ekspor GKI hilang {name}")
        if name.startswith(PREFIX + "rvh_") and sum(s == name for s, _ in actual) > 2:
            errors.append(f"Lebih dari dua konsumen {name}")
    return dict(retained=sorted(old & actual), added=sorted(actual - old),
                required=sorted(expected), errors=errors)


def selected():
    profile = Path(__file__).resolve().parents[2]
    manifest = profile.parents[1]
    read = runpy.run_path(str(manifest / "tools/module_list.py"))["read_module_list"]
    names = set()
    for name in ("modules.load", "stage2-modules.txt", "ondemand-modules.txt"):
        names.update(read(manifest / "devices/x6871" / name))
    for part in ("vendor_dlkm", "odm_dlkm"):
        names.update(read(profile / "devices/x6871/dlkm" / part / "full/modules.txt"))
    return {Path(n).stem for n in names}


def check_full(base, root, nm):
    # Dukung salinan build dan arsip datar hasil audit yang sama.
    lab = root / "out_bazel_7.3/m2"
    live = lab.is_dir()
    out = lab if live else root
    gki = root / ("bazel-bin/common/kernel_aarch64" if live else "gki")
    device = out / ("device" if live else "modules")
    table = out / ("device/Module.symvers" if live else "device.symvers")
    config = out / ("common/.config" if live else "mgk-final.config")
    abi = json.loads((out / "abi.json").read_text())
    if abi["errors"] or not base["objects"] or not pairs(base["symbols"]):
        raise ValueError("Periksa inventaris M3.0 dan audit M3.5")
    hashes = {name: digest for digest, name in
              (line.split() for line in (out / "modules.sha256").read_text().splitlines())}
    runtime = (out / "runtime.txt").read_text().splitlines()
    if len(set(runtime)) != len(runtime) or len(runtime) != abi["modules"]["oot"]:
        raise ValueError("Daftar OOT berbeda dari audit M3.5")
    for name in runtime:
        if Path(name).name != name or not name.endswith(".ko") or name.startswith("-"):
            raise ValueError(f"Nama modul tidak valid {name}")
        if hashlib.sha256((device / name).read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f"Checksum modul berbeda {name}")
    imports = subprocess.check_output([nm, "-A", "-u", *runtime], cwd=device, text=True)
    providers = {}
    for path in (gki / "Module.symvers", table):
        for line in path.read_text().splitlines():
            name, provider = line.split()[1:3]
            providers[name] = Path(provider).name
    result = compare(base["symbols"], imports, providers)
    errors = result["errors"]
    before = {Path(n).stem for n in base["objects"]}
    built = {Path(n).stem for n in (out / "objects.txt").read_text().splitlines()}
    chosen = {Path(n).stem for n in runtime}
    if chosen != built & selected():
        errors.append("Modul OOT berbeda dari daftar X6871")
    result.update(new_modules=sorted(built - before), excluded=sorted(built - chosen))
    if before - built or built - before != OPTIONAL or chosen - built:
        errors.append("Perubahan graf objek di luar modul tambahan profil full")
    order = [Path(n).stem for n in (out / "load-order.txt").read_text().splitlines()]
    if len(set(order)) != len(order):
        errors.append("Modul berulang dalam urutan muat")
    required = {owner for _, owner in result["required"]} | OPTIONAL | {"mtk_core_ctl"}
    if required - (set(order) & chosen):
        errors.append("Modul M3 tidak lengkap dalam urutan muat")
    strong = {(name, Path(obj).stem) for obj, kind, name in
              (line.rsplit(None, 2) for line in imports.splitlines()) if kind == "U"}
    for name, (owner, provider) in LINKS.items():
        if (name, owner) not in strong or providers.get(name) != provider or owner not in order:
            errors.append(f"Jalur {owner} ke {provider} lewat {name} tidak lengkap")
        elif provider != "vmlinux" and (provider not in order or order.index(provider) >= order.index(owner)):
            errors.append(f"Urutan muat {provider} sebelum {owner} tidak terpenuhi")
    if {"vip_engine", "task_turbo"} <= set(order) and (
            order.index("vip_engine") < order.index("task_turbo")):
        errors.append("VIP Engine mendahului Task Turbo")
    previous = {s for s in base["config"] if s.startswith("CONFIG_")}
    current = {s for s in config.read_text().splitlines() if s.startswith("CONFIG_")}
    result.update(config_added=sorted(current - previous), config_removed=sorted(previous - current))
    for flag in ("TRAN_SCHED_INTERFACE=y", "MTK_SCHED_VIP_TASK=y",
                 "MTK_TASK_TURBO=m", "MTK_VIP_ENGINE=m", "ANDROID_BINDER_IPC_RUST=y", "PINCTRL_MT6895=m"):
        if "CONFIG_" + flag not in current:
            errors.append(f"Konfigurasi hilang {flag}")
    result["not_checked"] = ["runtime", "ioctl", "registration"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="JSON inventaris M3.0")
    parser.add_argument("--full", type=Path, help="Salinan full atau arsip hasil M3.5")
    args = parser.parse_args()
    if bool(args.baseline) != bool(args.full):
        parser.error("Gunakan --baseline dan --full bersama")
    ws = Path.cwd()
    out = ws / "out_bazel_7.3"
    obj = out / "m2/obj"
    nm = runpy.run_path(str(Path(__file__).with_name("toolchain.py")))["clang_tool"](ws, "llvm-nm")
    symvers = ws / "bazel-bin/common/kernel_aarch64/Module.symvers"
    if args.full:
        base = json.loads(args.baseline.read_text())
        if base["stock_symvers_sha256"] != hashlib.sha256(symvers.read_bytes()).hexdigest():
            raise SystemExit("Ekspor M1 berbeda dari inventaris M3.0")
        result = check_full(base, args.full, nm)
        print(json.dumps(result, indent=2))
        if result["errors"]:
            raise SystemExit("Audit fitur gagal")
        return
    order = (obj / "modules.order").read_text().splitlines()
    if not order or len(order) != len(set(order)):
        raise SystemExit("modules.order kosong atau berulang")
    imports = subprocess.check_output([nm, "-A", "-u", *order], cwd=obj, text=True)
    exports = {line.split()[1] for line in symvers.read_text().splitlines()}
    symbols = inventory(imports, exports)
    modules = {Path(name).stem for name in order}
    configs = (out / "m2/common/.config").read_text().splitlines()
    report = {
        "objects": order,
        "stock_symvers_sha256": hashlib.sha256(symvers.read_bytes()).hexdigest(),
        "symbols": symbols,
        "optional_modules": {name: name in modules for name in sorted(OPTIONAL)},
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
