#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Local M4 checks only. No official ABI or hardware approval."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

PROFILE = Path(__file__).resolve().parents[2]
ROOT = PROFILE.parents[1]
full = runpy.run_path(str(PROFILE / "tools/build/verify-full.py"))
abi = full["abi"]
read_list = full["read_list"]
output = full["output"]
TRIGGER = "single_boot_dlkm.ko"
SIG = b"~Module signature appended~\n"


def worker_count():
    raw = os.environ.get("JOBS")
    if raw and raw.isdigit() and int(raw) > 0:
        return int(raw)
    return max(1, os.cpu_count() or 2)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
        return set(full["order"](graph, names))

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
    normal = full["order"](graph, first) + batch + late
    require(normal.index("task_turbo.ko") < normal.index("vip_engine.ko"), "Urutan VIP salah")


def verify(lab, work, *, evidence=None):
    out = work / "out"
    gki = lab / "bazel-bin/common/kernel_aarch64"
    modules = work / "stage/rd/lib/modules"
    config = (out / ".config").read_text().splitlines()
    for opt in ("SINGLE_BOOT_LOADER", "RD_ZSTD", "PAGE_SIZE_4KB", "MODULE_SIG", "MODVERSIONS"):
        require(f"CONFIG_{opt}=y" in config, opt)
    require("CONFIG_INITRAMFS_FORCE=y" not in config, "INITRAMFS_FORCE aktif")
    base = (gki / "kernel_aarch64_dot_config").read_text().splitlines()
    if (lab / "single_boot").is_dir():
        require(base == config, "Konfigurasi relink berbeda dari M3")
        cert = (gki / "signing_key.x509").read_bytes()
        require(cert and cert in (out / "arch/arm64/boot/Image").read_bytes(),
                "Sertifikat produksi M3 tidak ada di Image")

    def invariant(lines):
        return {x for x in lines if x.startswith("CONFIG_") and not x.startswith((
            "CONFIG_LOCALVERSION_AUTO=", "CONFIG_MODULE_SCMVERSION=", "CONFIG_MODULE_SIG_KEY=",
            "CONFIG_SINGLE_BOOT_LOADER=", "CONFIG_INITRAMFS_"))}
    require(invariant(base) == invariant(config), "Konfigurasi GKI berubah di luar profil M4")
    require(digest(out / "certs/signing_key.x509") == digest(gki / "signing_key.x509"), "Sertifikat berbeda")
    require(full["symbols"](out / "vmlinux.symvers") == full["symbols"](gki / "vmlinux.symvers"),
            "Ekspor relink berubah")
    providers = full["symbols"](out / "vmlinux.symvers")
    signed = set(read_list(lab / "gki/m1/modules-production.txt"))
    required = {"cfg80211.ko", "mac80211.ko", "zram.ko", "zsmalloc.ko", "incrementalfs.ko"}
    require(required <= signed, "Daftar GKI tidak lengkap")
    reference = output("modinfo", "-F", "vermagic", gki / "cfg80211.ko")
    release = (out / "include/config/kernel.release").read_text().strip()
    require(reference.split()[0] == release and abi["parse_vermagic"](reference) ==
            ("7.3", "android18-0", "4k", "SMP preempt mod_unload modversions aarch64"), reference)
    allowed = set((lab / "gki/cache/last_build/common/abi_symbollist.raw").read_text().split())
    require(allowed, "Daftar simbol kosong")
    errors = []
    abi["check_load_and_dep"]("single_boot", str(modules), "x6871", errors)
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
            exports, weak, crcs, magic = abi["parse_ko"](str(path))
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
    first, recovery, batch, late = [read_list(modules / f) for f in
                                    ("modules.load", "modules.load.recovery", "single_boot_batch.load",
                                     "single_boot_post_vendor.load")]
    device = ROOT / "devices/x6871"
    require(first == read_list(device / "modules.load") + [TRIGGER], "Daftar awal berubah")
    require(recovery == read_list(device / "modules.load.recovery"), "Daftar recovery berubah")
    phases(graph, first, recovery, batch, late, set(read_list(device / "stage2-modules.txt")))
    requested = set(read_list(lab / "out_bazel_7.3/m2/load-order.txt"))
    loaded = set(full["order"](graph, first)) | set(batch) | set(late)
    require(requested <= loaded, f"Modul M3 hilang {requested - loaded}")
    if evidence is not None:
        evidence.update(imports=imports, providers=providers, graph=graph, signed=signed)
    return dict(official="NOT RUN", profile="M4 experimental", release=release, vermagic=reference,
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
    print("M4", len(report["sha256"]), "modul", report["counts"], "ABI resmi NOT RUN")
