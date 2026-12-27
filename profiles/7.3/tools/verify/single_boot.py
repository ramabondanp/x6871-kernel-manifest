#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the staged modules against the relinked kernel. Local build only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS), str(TOOLS.parents[2] / "tools")]
from helpers import digest, require
from module_abi import check_load_and_dep, parse_ko
from module_list import read_module_list
from verify.modules import order, output, symbols

ROOT = TOOLS.parents[2]
TRIGGER = "single_boot_dlkm.ko"
SIG = b"~Module signature appended~\n"


def worker_count():
    raw = os.environ.get("JOBS")
    if raw and raw.isdigit() and int(raw) > 0:
        return int(raw)
    return max(1, os.cpu_count() or 2)


def verify_signature(path, cert, tmp):
    data = path.read_bytes()
    require(data.endswith(SIG), f"Tanda tangan hilang {path.name}")
    end = len(data) - len(SIG)
    size = int.from_bytes(data[end - 4:end], "big")
    require(0 < size < end - 12 and data[end - 10] == 2, f"PKCS#7 tidak valid {path.name}")
    sig_file = tmp / f"{path.name}.sig"
    data_file = tmp / f"{path.name}.data"
    sig_file.write_bytes(data[end - 12 - size:end - 12])
    data_file.write_bytes(data[:end - 12 - size])
    try:
        subprocess.run(["openssl", "cms", "-verify", "-binary", "-inform", "DER", "-in", sig_file,
                        "-content", data_file, "-nointern", "-certfile", cert, "-noverify",
                        "-out", "/dev/null"], check=True, stderr=subprocess.PIPE)
    finally:
        sig_file.unlink(missing_ok=True)
        data_file.unlink(missing_ok=True)


def phases(graph, first, recovery, batch, late, seeds):
    def closure(names):
        return set(order(graph, names))

    require(first and first[-1] == TRIGGER and TRIGGER not in recovery, "Trigger salah fase")
    ready = closure(first)
    require("cfg80211.ko" in late, "cfg80211 harus menunggu vendor")
    require("incrementalfs.ko" in ready | set(batch), "IncFS terlambat")
    require(not (ready | set(batch)) & seeds, "Modul firmware dimuat terlalu awal")
    for name in batch + late:
        require(name not in ready and name in graph, f"Modul ganda atau hilang {name}")
        require(graph[name] <= ready, f"Urutan salah {name} {graph[name] - ready}")
        ready.add(name)
    require(ready | closure(recovery) == set(graph), "Modul tidak terjangkau")
    for name in ("task_turbo.ko", "vip_engine.ko", "hiber.ko", "trans_sched.ko"):
        require(name in ready, f"Modul wajib hilang {name}")
    require("scheduler.ko" in graph["trans_sched.ko"], "Dependensi trans_sched hilang")
    normal = order(graph, first) + batch + late
    require(normal.index("task_turbo.ko") < normal.index("vip_engine.ko"), "Urutan VIP salah")


def verify(lab, work, *, evidence=None):
    out = work / "out"
    gki = lab / "gki"
    modules = work / "stage/rd/lib/modules"
    config = (out / ".config").read_text().splitlines()
    for opt in ("SINGLE_BOOT_LOADER", "RD_ZSTD", "PAGE_SIZE_4KB", "MODULE_SIG", "MODVERSIONS"):
        require(f"CONFIG_{opt}=y" in config, opt)
    require("CONFIG_INITRAMFS_FORCE=y" not in config, "INITRAMFS_FORCE aktif")
    base = (gki / ".config").read_text().splitlines()
    require(base == config, "Konfigurasi relink berbeda dari build kernel")
    cert = (gki / "signing_key.x509").read_bytes()
    require(cert and cert in (out / "arch/arm64/boot/Image").read_bytes(),
            "Sertifikat modul GKI tidak ada di Image")
    require(digest(out / "certs/signing_key.x509") == digest(gki / "signing_key.x509"), "Sertifikat berbeda")
    require(symbols(out / "vmlinux.symvers") == symbols(gki / "vmlinux.symvers"),
            "Ekspor relink berubah")
    providers = symbols(out / "vmlinux.symvers")
    signed = set(read_module_list(lab / "evidence/modules-production.txt"))
    required = {"cfg80211.ko", "mac80211.ko", "zram.ko", "zsmalloc.ko", "incrementalfs.ko"}
    require(required <= signed, "Daftar GKI tidak lengkap")
    reference = output("modinfo", "-F", "vermagic", gki / "cfg80211.ko")
    release = (out / "include/config/kernel.release").read_text().strip()
    require(release == (gki / "include/config/kernel.release").read_text().strip() and
            reference.split(None, 1) == [release, "SMP preempt mod_unload modversions aarch64"], reference)
    allowed = set((lab / "gki/abi_symbollist.raw").read_text().split())
    # Daftar ini hanya boleh kosong pada basis tanpa KMI seperti android-mainline.
    require(allowed or not (lab / "common/gki/aarch64/symbols").is_dir(), "Daftar simbol kosong")
    errors = []
    check_load_and_dep(str(modules), errors)
    require(not errors, errors)
    imports, hashes, outside, graph = {}, {}, {}, {}
    ko_paths = sorted(modules.glob("*.ko"))
    workers = worker_count()
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        cert = tmp / "cert.pem"
        subprocess.run(["openssl", "x509", "-inform", "DER", "-in", gki / "signing_key.x509",
                        "-out", cert], check=True)

        def inspect_module(path):
            name = path.name
            sha = digest(path)
            if name in signed:
                require(sha == digest(gki / name), f"GKI berubah {name}")
                verify_signature(path, cert, tmp)
            exports, weak, crcs, magic = parse_ko(str(path))
            require(magic == reference, f"Vermagic berbeda {name}")
            strong = {line.split()[-1] for line in output("llvm-nm", "-u", path).splitlines()
                      if line.split()[0] == "U"}
            require(crcs and strong <= crcs.keys(), f"CRC hilang {name} {strong - crcs.keys()}")
            declared = output("modinfo", "-F", "depends", path)
            return name, sha, exports, weak, crcs, declared

        declared_map = {}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for name, sha, exports, weak, crcs, declared in pool.map(inspect_module, ko_paths):
                hashes[name] = sha
                imports[name] = weak, crcs
                declared_map[name] = declared
                for symbol, crc in exports.items():
                    require(symbol not in providers, f"Ekspor ganda {symbol}")
                    providers[symbol] = crc, name

    require(signed <= hashes.keys(), f"GKI hilang {signed - hashes.keys()}")
    for name, (weak, crcs) in imports.items():
        deps = set()
        for symbol, crc in crcs.items():
            if symbol in weak and symbol not in providers:
                continue
            require(symbol in providers and providers[symbol][0] == crc, f"Simbol/CRC {name} {symbol}")
            owner = providers[symbol][1]
            if owner != "vmlinux":
                deps.add(owner)
        declared = declared_map[name]
        require({d.replace("-", "_") for d in declared.split(",") if d} ==
                {Path(d).stem.replace("-", "_") for d in deps},
                f"Dependensi berbeda {name}")
        graph[name] = deps
        outside[name] = sorted(crcs.keys() - allowed)

    dep = {}
    for row in (modules / "modules.dep").read_text().splitlines():
        name, refs = row.split(":")
        dep[Path(name).name] = {Path(x).name for x in refs.split()}
    for name, deps in graph.items():
        require(deps <= dep[name], f"modules.dep tidak lengkap {name}")
    first, recovery, batch, late = [read_module_list(modules / f) for f in
                                    ("modules.load", "modules.load.recovery", "single_boot_batch.load",
                                     "single_boot_post_vendor.load")]
    device = ROOT / "devices/x6871"
    require(first == read_module_list(device / "modules.load") + [TRIGGER], "Daftar awal berubah")
    require(recovery == read_module_list(device / "modules.load.recovery"), "Daftar recovery berubah")
    phases(graph, first, recovery, batch, late, set(read_module_list(device / "stage2-modules.txt")))
    requested = set(read_module_list(lab / "modules/load-order.txt"))
    loaded = set(order(graph, first)) | set(batch) | set(late)
    require(requested <= loaded, f"Modul hilang dari staging {requested - loaded}")
    if evidence is not None:
        evidence.update(imports=imports, providers=providers, graph=graph, signed=signed)
    return dict(official="NOT RUN", release=release, vermagic=reference,
                sha256=hashes, signed_gki=len(signed), out_of_list=outside,
                counts=dict(first=len(first), recovery=len(recovery), batch=len(batch), late=len(late)),
                versioned_imports=sum(len(c) for _, c in imports.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    report = verify(args.lab.resolve(), args.work.resolve())
    (args.work / "modules.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Single Boot", len(report["sha256"]), "modul", report["counts"], "ABI resmi NOT RUN")
