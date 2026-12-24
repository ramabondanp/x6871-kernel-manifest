#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Audit a single linked X6871 build, independent of official KMI approval."""

import argparse
from collections import Counter
from graphlib import TopologicalSorter
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

TOOLS = Path(__file__).resolve().parents[1]
PROFILE = TOOLS.parent
ROOT = PROFILE.parents[1]
abi = runpy.run_path(str(ROOT / "tools/verify-kmi-abi.py"))
objects = runpy.run_path(str(TOOLS / "build/objects.py"))
read_list = objects["read_list"]

manifest = runpy.run_path(str(TOOLS / "build/verify-manifest.py"))
COMMON_PIN, AOSP_PIN = manifest["common_pins"]()
FULL_SUFFIX = f"-g{COMMON_PIN[:12]}-x6871-rama982-4k"


def symbols(path):
    result = {}
    for line in path.read_text().splitlines():
        crc, name, provider, *_ = line.split()
        if name in result:
            raise ValueError(f"Ekspor ganda {name} di {path}")
        result[name] = (int(crc, 16), Path(provider).name)
    if not result:
        raise ValueError(f"Daftar ekspor kosong {path}")
    return result


def changed(stock, full):
    return {
        "added": sorted(full.keys() - stock.keys()),
        "removed": sorted(stock.keys() - full.keys()),
        "crc_changed": sorted(k for k in stock.keys() & full.keys() if stock[k][0] != full[k][0]),
    }


def stock_delta(path, full, release):
    stock_release = path.parent / "include/config/kernel.release"
    if not path.is_file() or not stock_release.is_file():
        return None
    expected = release.removesuffix(FULL_SUFFIX) + f"-g{AOSP_PIN[:12]}-4k"
    if not release.endswith(FULL_SUFFIX) or stock_release.read_text().strip() != expected:
        return None
    return changed(symbols(path), full)


def order(graph, requested):
    # The dependency closure must precede each requested module.
    result = []
    seen = set()
    def add(name):
        if name in seen:
            return
        if name not in graph:
            raise ValueError(f"Modul tidak tersedia {name}")
        for dep in sorted(graph[name]):
            add(dep)
        seen.add(name)
        result.append(name)
    tuple(TopologicalSorter(graph).static_order())
    for name in requested:
        add(name)
    return result


def output(*cmd):
    return subprocess.check_output(cmd, text=True).strip()


def layouts(gki, obj):
    rq = runpy.run_path(str(TOOLS / "audit/check-rq-layout.py"))
    fields = {"rq", *rq["CLOCKS"]}
    reference = None
    for path in (gki / "vmlinux", obj / "scheduler/scheduler.o",
                 obj / "cpufreq_sugov_ext/cpufreq_sugov_ext.o",
                 obj / "mtk_core_ctl/mtk_core_ctl.o"):
        dump = output("llvm-dwarfdump", "--name=rq", "--show-children", path)
        # Rust bindings also contain a zero-sized opaque rq.
        entries = [e for e in dump.split("\n\n") if "DW_TAG_structure_type" not in e
                   or "kernel/sched/sched.h" in e]
        layout = rq["layout"]("\n\n".join(entries))
        if layout.keys() != fields or (reference and reference != layout):
            raise ValueError(f"Layout rq berbeda {path} {layout} vs {reference}")
        reference = layout
    dump = output("llvm-dwarfdump", "--name=mtk_task", obj / "scheduler/scheduler.o")
    sizes = {int(size, 0) for size in re.findall(r"DW_AT_byte_size\s+\((0x[0-9a-f]+|[0-9]+)\)", dump)}
    if len(sizes) != 1 or not 0 < max(sizes) <= 512:
        raise ValueError(f"Ukuran mtk_task tidak valid {sizes}")
    return {"rq": reference, "mtk_task": sizes.pop()}


def binder_probes():
    probes = {
        "trans_sched.ko": {"android_vh_rust_binder_oneway": "ux_oneway"},
        "hiber.ko": {f"android_vh_rust_binder_{name}": f"binder_{name}_handler"
                     for name in ("trans", "reply", "alloc", "pending")},
    }
    for module, prefix in (("task_turbo.ko", "turbo"), ("vip_engine.ko", "vip")):
        probes[module] = {
            "android_vh_rust_binder_inherit_priority": f"{prefix}_set_priority",
            "android_vh_rust_binder_release_priority": f"{prefix}_restore_priority",
        }
    return probes


def wrapper_hashes(vmlinux, files, *, staged=False):
    # UFS splits its static table into individual fields. MET assigns its
    # probes via met_tracepoint_probe_reg after looking up each name.
    probes = {
        "task_turbo.ko": {
            "android_rvh_" + name: "probe_android_rvh_" + name
            for name in ("rtmutex_prepare_setprio", "prepare_prio_fork", "finish_prio_fork",
                         "set_user_nice", "setscheduler", "set_task_comm")
        },
        "vip_engine.ko": {
            "android_rvh_prepare_prio_fork": "probe_android_rvh_prepare_prio_fork",
        },
        "ufs-mediatek-mod.ko": {
            "android_vh_ufs_send_command": "ufs_mtk_trace_vh_send_command",
            "android_vh_ufs_compl_command": "ufs_mtk_trace_vh_compl_command",
            "android_vh_ufs_check_int_errors": "ufs_mtk_trace_vh_check_int_errors",
        },
        "met.ko": {
            "sched_switch": "met_sched_switch",
            "pm_qos_update_request": "pm_qos_update_request",
            "pm_qos_update_target": "pm_qos_update_target",
            "workqueue_execute_start": "probe_workqueue_execute_start",
            "workqueue_execute_end": "probe_workqueue_execute_end",
        },
    }
    for module, callbacks in binder_probes().items():
        probes.setdefault(module, {}).update(callbacks)
    if staged and "met.ko" not in files:
        del probes["met.ko"]
    return check_probe_hashes(vmlinux, files, probes)


def check_probe_hashes(vmlinux, files, probes):
    scanner = runpy.run_path(str(ROOT / "tools/scan-cfi-tracepoints.py"))
    expected = {}
    scanner["build_expected_hashes"](scanner["Elf"](str(vmlinux)), expected)
    result = {}
    for module, pairs in probes.items():
        elf = scanner["Elf"](str(files[module]))
        functions = scanner["build_func_hashes"](elf)
        for hook, callback in pairs.items():
            hashes = [h for h, name in functions.values() if name == callback]
            if hook not in expected or hashes != [expected[hook]]:
                raise ValueError(f"KCFI {module} {hook} {callback}: {hashes} vs {expected.get(hook)}")
            result[f"{module}/{hook}"] = f"{hashes[0]:08x}"
    return result


def check(lab, ws, reference):
    out = lab / "out_bazel_7.3/m2"
    obj = out / "obj"
    common = out.parent / "in-tree/common"
    gki = lab / "bazel-bin/common/kernel_aarch64"
    stock = Path(os.environ.get("STOCK_SYMVERS", ws / "bazel-bin/common/kernel_aarch64/Module.symvers"))
    production = read_list(lab / "gki/m1/modules-production.txt")
    if not production:
        raise ValueError("Inventaris GKI kosong")
    release = (gki / "include/config/kernel.release").read_text().strip()
    if not release.endswith(FULL_SUFFIX):
        raise ValueError(f"Release full harus berakhiran {FULL_SUFFIX}, gunakan lab baru")
    magic = output("modinfo", "-F", "vermagic", gki / production[0])
    if not magic.startswith(release + " "):
        raise ValueError("Release GKI tidak cocok")
    for config in (common / ".config", gki / "kernel_aarch64_dot_config"):
        options = set(config.read_text().splitlines())
        for flag in ("CFI", "CFI_ICALL_NORMALIZE_INTEGERS", "MODVERSIONS"):
            if f"CONFIG_{flag}=y" not in options or "CONFIG_CFI_PERMISSIVE=y" in options:
                raise ValueError(f"Konfigurasi {config} tidak cocok untuk {flag}")
    for path in (obj / "scheduler/eas/.sched_main.o.cmd", obj / "task_turbo/.task_turbo.o.cmd",
                 obj / "scheduler/eas/.vip.o.cmd", obj / "trans_sched/trans/.ux.o.cmd"):
        if "-fsanitize=kcfi" not in path.read_text():
            raise ValueError(f"Flag KCFI hilang {path}")
    full = symbols(gki / "Module.symvers")
    delta = stock_delta(stock, full, release)
    allowed = {Path(p).stem for p in production} | {"vmlinux"}
    providers = {k: v for k, v in full.items() if v[1] in allowed}
    files = {name: gki / name for name in production}
    groups = {"gki": len(files)}
    # Use production GKI modules from the signed GKI set. Only MGK
    # extensions declared for the device may enter the runtime inventory.
    extensions = objects["mgk_modules"](lab) - set(production)
    if "# CONFIG_ARM_FFA_TRANSPORT is not set" in (common / ".config").read_text().splitlines():
        # entry_level_legacy.config selects the vendor FF-A implementation.
        extensions -= {"ffa-core.ko", "ffa-module.ko"}
    # X6871 selects the device implementations in mt6895_modules.bzl.
    device_overrides = {"mtk-socinfo.ko", "mt6363-regulator.ko"}
    extensions -= device_overrides
    mgk_providers = {Path(name).stem for name in extensions}
    for group, folder, table in (("mgk", common, "modules-only.symvers"),
                                 ("oot", out / "device", "Module.symvers")):
        modules = [folder / Path(row).with_suffix(".ko") for row in
                   (folder / "modules.order").read_text().splitlines()]
        if group == "oot" and {path.name for path in modules} != set(read_list(out / "runtime.txt")):
            raise ValueError("Modul hasil penautan berbeda dari pilihan X6871")
        groups[group] = 0
        for path in modules:
            if group == "mgk" and path.name not in extensions:
                continue
            if path.name in files or not path.is_file():
                raise ValueError(f"Modul ganda atau hilang {path}")
            files[path.name] = path
            groups[group] += 1
        if group == "mgk" and extensions - files.keys():
            raise ValueError(f"Modul MGK tidak lengkap {sorted(extensions - files.keys())}")
        for name, entry in symbols(folder / table).items():
            if group == "mgk" and entry[1] not in mgk_providers:
                if entry[1] in allowed and providers.get(name) != entry:
                    raise ValueError(f"Ekspor MGK berbeda dari GKI {name}")
                continue
            if name in providers or entry[1] + ".ko" not in files:
                raise ValueError(f"Penyedia simbol ganda atau tidak ditemukan {name} {entry}")
            providers[name] = entry
    if device_overrides - files.keys():
        raise ValueError("Implementasi regulator atau socinfo X6871 tidak lengkap")
    if "ffa_v11.ko" not in files:
        raise ValueError("Penyedia FF-A X6871 tidak tersedia")
    errors, graph, hashes = [], {}, []
    imports = Counter()
    for name, path in sorted(files.items()):
        exports, weak, crcs, vermagic = abi["parse_ko"](str(path))
        if vermagic != magic:
            errors.append(f"{name} vermagic {vermagic}")
        strong = {row.split()[-1] for row in output("llvm-nm", "-u", path).splitlines()
                  if row.split()[0] == "U"}
        if not crcs or strong - crcs.keys():
            errors.append(f"{name} tanpa CRC {sorted(strong - crcs.keys())}")
        if name == "trans_sched.ko":
            for symbol, owner in (("g_trans_sched_interface", "scheduler"),
                                  ("__tracepoint_android_vh_rust_binder_oneway", "vmlinux")):
                if symbol not in strong or providers.get(symbol, (None, None))[1] != owner:
                    errors.append(f"{name} tidak memakai {symbol} dari {owner}")
        deps = set()
        for sym, crc in crcs.items():
            if sym in weak and sym not in providers:
                continue
            imports[sym] += 1
            if sym not in providers or providers[sym][0] != crc:
                errors.append(f"{name} impor/CRC {sym} {crc:#x} {providers.get(sym)}")
                continue
            provider = providers[sym][1]
            if provider != "vmlinux":
                deps.add(provider + ".ko")
        for sym, crc in exports.items():
            if providers.get(sym) != (crc, path.stem):
                errors.append(f"{name} ekspor {sym} berbeda")
        declared = set(filter(None, output("modinfo", "-F", "depends", path).split(",")))
        if {d.replace("-", "_") for d in declared} != {Path(d).stem.replace("-", "_") for d in deps}:
            errors.append(f"{name} dependensi {sorted(declared)} vs {sorted(deps)}")
        graph[name] = deps
        hashes.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}\n")
    device = ROOT / "devices/x6871"
    requested = []
    for name in ("modules.load", "stage2-modules.txt", "ondemand-modules.txt"):
        requested.extend(read_list(device / name))
    for part in ("vendor_dlkm", "odm_dlkm"):
        requested.extend(read_list(PROFILE / "devices/x6871/dlkm" / part / "full/modules.load"))
    plan = order(graph, requested)
    report = dict(release=release, modules=groups, imports=sum(imports.values()),
                  unique_imports=len(imports), delta=delta, stock_delta=delta is not None,
                  errors=errors, official="NOT RUN")
    if reference:
        ref = abi["load_abi_stg"](reference)
        if not ref:
            raise ValueError("Referensi STG kosong")
        report["provisional"] = changed({k: (v, "") for k, v in ref.items()}, full)
    (out / "modules.sha256").write_text("".join(hashes))
    (out / "load-order.txt").write_text("".join(m + "\n" for m in plan))
    print(release, groups, len(plan), "modul dalam urutan dependensi")
    if delta is None:
        print("CRC impor", sum(imports.values()), "selisih GKI dilewati (stock untuk pin ini tidak tersedia)")
    else:
        print("CRC impor", sum(imports.values()), "selisih GKI",
              {k: len(v) for k, v in delta.items()})
    report["layouts"] = layouts(gki, obj)
    print("Layout", report["layouts"])
    report["wrapper_hashes"] = wrapper_hashes(gki / "vmlinux", files)
    print("KCFI Binder, RVH, UFS dan MET", report["wrapper_hashes"])
    (out / "abi.json").write_text(json.dumps(report, indent=2) + "\n")
    with tempfile.TemporaryDirectory(dir=out) as directory:
        for name, path in files.items():
            (Path(directory) / name).symlink_to(path.resolve(strict=True))
        scan = subprocess.run([sys.executable, ROOT / "tools/scan-cfi-tracepoints.py",
                               "--vmlinux", gki / "vmlinux", "--modules", directory, "--verbose"],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (out / "cfi.txt").write_text(scan.stdout)
        print("Pasangan KCFI langsung", sum(row.startswith("OK ") for row in scan.stdout.splitlines()))
        print(scan.stdout.splitlines()[-1])
        if scan.returncode or "SKIP " in scan.stdout or "pairs checked: 0," in scan.stdout:
            raise ValueError("Pemeriksaan CFI gagal")
    if errors:
        raise ValueError(f"{len(errors)} masalah ABI lokal, contoh {errors[:5]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("ws", type=Path)
    parser.add_argument("--provisional", type=Path)
    args = parser.parse_args()
    check(args.lab, args.ws, args.provisional)
