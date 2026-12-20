#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Reproduce the historical M5.3 review in a new directory. Active verification
uses the build ABI; never update the reviewed allowlist from a candidate."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

TOOLS = Path(__file__).resolve().parents[1]
M52_PIN = "3859d07ba248c7b8bb6f26391665fed28b5983d6"
base = runpy.run_path(str(TOOLS / "historical/check-m5-baseline.py"))
audit = runpy.run_path(str(TOOLS / "abi/verify-m5.py"))
archive_files = runpy.run_path(str(TOOLS / "single-boot/pack.py"))["archive_files"]
abi, require, digest = audit["abi"], audit["require"], audit["digest"]


def inputs(root, dist):
    # M5.2 freezes the original build metadata separately from the ABI inputs.
    hashes = {name: sha for sha, name in
              (row.split() for row in (Path(__file__).with_name("abi-m5.sha256")).read_text().splitlines()
               if row and not row.startswith("#"))}
    for name, expected in hashes.items():
        if name not in {"m4/.config", "m4/.buildinfo"}:
            require(digest(root / name) == expected, f"Acuan M5.2 berbeda {name}")
    for name in ("manifest.xml", "M3.sha256", "full.lock", "vmlinux.symvers"):
        require(digest(dist / name) == hashes["m4/" + name], f"Paket M4 berbeda {name}")
    # Both locks were checked against the frozen digest above.
    audit["check_package"](dist, pin=M52_PIN, lock_path=root / "m4/full.lock",
                           require_target=False)
    before, _ = base["check_dump"](root / "m1")
    full, arm64 = base["check_dump"](root / "m4")
    return before, full, arm64


def scan(ws, dist, root, arm64):
    report = json.loads((dist / "modules.json").read_text())
    reference = (root / "m4/kernel.release").read_text().strip()
    require(report["release"] == reference, "Rilis M4 berbeda")
    signed = {Path(n).name for n in (ws / "out_bazel_7.3/m1/modules-production.txt").read_text().splitlines()}
    bzl = ws / "common/bazel/modules_private.bzl"
    require(audit["git"](ws / "common", "rev-parse", "HEAD") == M52_PIN
            and not audit["git"](ws / "common", "status", "--porcelain", "--", "bazel/modules_private.bzl"),
            "Aturan proteksi GKI berbeda dari pin")
    protected = signed & abi["load_protected_gki_basenames"](bzl, abi["load_unprotected_gki_mods"](bzl))
    require(len(signed) == report["signed_gki"] == 90 and len(protected) == 85, "Set GKI berbeda")
    providers = {n: (crc, "vmlinux") for n, crc in base["read_exports"](dist / "vmlinux.symvers").items()}
    imports = {}
    archive = subprocess.check_output(["zstd", "-dc", dist / "initramfs.cpio.zst"])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cert = tmp / "cert.pem"
        subprocess.run(["openssl", "x509", "-inform", "DER", "-in", dist / "signing_key.x509",
                        "-out", cert], check=True)
        for entry, data in archive_files(archive):
            if not entry.endswith(".ko"):
                continue
            name = Path(entry).name
            require(data and hashlib.sha256(data).hexdigest() == report["sha256"].get(name), name)
            path = tmp / name
            path.write_bytes(data)
            if name in signed:
                audit["single"]["verify_signature"](path, cert, tmp)
            exports, weak, crcs, magic = abi["parse_ko"](str(path))
            require(magic == report["vermagic"] and magic.split()[0] == reference, name)
            require(sorted(crcs.keys() - arm64.keys()) == report["out_of_list"][name], name)
            imports[name] = weak, crcs
            for symbol, crc in exports.items():
                require(symbol not in providers, f"Penyedia ganda {symbol}")
                providers[symbol] = crc, name
    require(signed <= imports.keys() == report["sha256"].keys() == report["out_of_list"].keys()
            and len(imports) == 502, "Set M4 berbeda")
    require(sum(len(c) for _, c in imports.values()) == report["versioned_imports"], "Jumlah impor berbeda")
    return imports, providers, protected


def review(imports, providers, protected, arm64):
    for module, (weak, crcs) in imports.items():
        missing = crcs.keys() - providers.keys() - weak
        require(not missing, f"Impor tanpa penyedia {module} {sorted(missing)}")
    result = audit["compare"](imports, providers, protected, arm64, set(arm64))
    require(not result["crc"], "CRC arm64 berbeda")
    consumers = defaultdict(set)
    for module, symbols in result["non_kmi"].items():
        for symbol in symbols:
            consumers[symbol].add(module)
    return consumers


def write_scope(dest, consumers, before, full, arm64, providers, stg, source):
    require(consumers and not consumers.keys() & arm64.keys(), "Daftar tambahan kosong atau tumpang tindih")
    rows = ["symbol\tprovider\tcrc_m1\tcrc_m4\tconsumers"]
    for name, users in sorted(consumers.items()):
        crc, owner = providers[name]
        require(owner == "vmlinux" and full.get(name) == crc and users, f"Ekspor tidak cocok {name}")
        old = f"0x{before[name]:08x}" if name in before else "-"
        rows.append(f"{name}\t{owner}\t{old}\t0x{crc:08x}\t{','.join(sorted(users))}")
    dest.mkdir()
    (dest / "consumers.tsv").write_text("\n".join(rows) + "\n")
    (dest / "x6871.raw").write_text("".join(n + "\n" for n in sorted(consumers)))
    scope = dest / "abi_symbollist"
    names = arm64.keys() | consumers.keys()
    scope.write_text("[abi_symbol_list]\n" + "".join(f"  {name}\n" for name in sorted(names)))
    output = dest / "abi.stg"
    subprocess.run([stg, "--symbols", f":{scope}", "--output", output, "--stg", source], check=True)
    require(base["load_stg"](output) == {n: full[n] for n in names}, "Cakupan atau CRC STG berbeda")
    files = ("x6871.raw", "consumers.tsv", "abi_symbollist", "abi.stg")
    (dest / "SHA256SUMS").write_text("".join(f"{digest(dest / f)}  {f}\n" for f in files))
    print(len(consumers), "tambahan,", len(set.union(*consumers.values())), "modul,",
          sum(map(len, consumers.values())), "pasangan,", len(names), "simbol lokal")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "dist", "dest"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    ws = Path.cwd()
    os.environ["PATH"] = os.pathsep.join([str(ws / "prebuilts/clang/host/linux-x86/clang-r596125/bin"),
                                         os.environ["PATH"], str(ws / "bazel-out/k8-opt-exec/bin/build/kernel")])
    before, full, arm64 = inputs(args.baseline, args.dist)
    imports, providers, protected = scan(ws, args.dist, args.baseline, arm64)
    consumers = review(imports, providers, protected, arm64)
    write_scope(args.dest.resolve(), consumers, before, full, arm64, providers,
                os.environ["STG"], args.baseline / "m4/abi-full.stg")


if __name__ == "__main__":
    main()
