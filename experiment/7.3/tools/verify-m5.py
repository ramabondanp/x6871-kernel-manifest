#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the eight provisional Single Boot checks against Gerrit 4468023 PS6."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

TOOLS = Path(__file__).resolve().parent
PROFILE = TOOLS.parent
ROOT = PROFILE.parents[1]
single = runpy.run_path(str(TOOLS / "verify-single-boot.py"))
full, abi = single["full"], single["abi"]
require, digest = single["require"], single["digest"]
read_list = single["read_list"]
PS6 = "f0498e2f97d950ad30931896a57de0df2d85c55fa701c2055029419f682cb072"
PIN = "f737500ce56abe03552e81a470e40e78f905e98f"


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def check_package(dist):
    subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=dist, check=True)
    info = dict(x.split("=", 1) for x in (dist / ".buildinfo").read_text().splitlines())
    require(info["profile"] == "M4-experimental" and info["common"] == PIN, "Pin M4 berbeda")
    lock = dict(line.split("=", 1) for line in (PROFILE / "full.lock").read_text().splitlines()
                if line and not line.startswith("#"))
    require((info["kernel_commit"], info["vendor_commit"]) == (lock["commit"], lock["vendor_commit"]),
            "Commit modul berbeda dari full.lock")
    require(info["kernel_dirty_files"] == info["vendor_dirty_files"] == "0", "Sumber modul kotor")
    require(digest(PROFILE / "full.lock") == digest(dist / "full.lock"), "Pin modul berbeda")
    return info


def provenance(ws, lab, work, dist):
    info = check_package(dist)
    for tree, key in (("kernel_device_modules-7.3", "kernel_commit"),
                      ("vendor/mediatek/kernel_modules", "vendor_commit")):
        require(git(lab / tree, "rev-parse", "HEAD") == info[key] and
                not git(lab / tree, "status", "--porcelain"), tree)
    for tree in (ws, lab, work):
        require(git(tree / "common", "rev-parse", "HEAD") == PIN, "Pin common berbeda")
    require(not git(ws / "common", "status", "--porcelain"), "Checkout utama berubah")
    patch = PROFILE / "patches/single-boot/loader.patch"
    require(info["patch_sha256"] == digest(patch), "Patch M4 berbeda")
    series = PROFILE / "patches/common-7.3"
    subprocess.run(["sha256sum", "--quiet", "-c", dist / "M3.sha256"], cwd=series, check=True)
    with tempfile.TemporaryDirectory() as tmp:
        def index(*args):
            subprocess.run(["git", *args], cwd=work / "common", check=True,
                           env=dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index")))
        index("read-tree", PIN)
        for name in (series / "series").read_text().splitlines():
            if name and not name.startswith("#"):
                index("apply", "--cached", series / name)
        index("diff", "--cached", "--quiet", git(lab / "common", "write-tree"))
        index("apply", "--cached", patch)
        index("diff", "--quiet")
    require(not git(lab / "common", "diff", "--name-only"), "Sumber M3 berubah")
    for tree in (lab, work):
        require(not git(tree / "common", "ls-files", "--others", "--exclude-standard"),
                "Sumber tambahan di common")
    for name in (".config", "vmlinux.symvers"):
        require(digest(work / "out" / name) == digest(dist / name), name)
    require(digest(work / "out/arch/arm64/boot/Image") == digest(dist / "Image"), "Image berbeda")


def compare(imports, providers, protected, reference, allowed):
    """Count each importer/symbol once and separate vmlinux from module exports."""
    errors = defaultdict(dict)
    unlisted = defaultdict(list)
    outside = defaultdict(lambda: defaultdict(list))
    for name, (weak, crcs) in imports.items():
        for symbol, crc in crcs.items():
            if symbol in weak and symbol not in providers:
                continue
            actual, owner = providers[symbol]
            require(actual == crc, f"CRC lokal berbeda {name} {symbol}")
            if symbol not in allowed:
                outside[owner][name].append(symbol)
            if symbol in reference and reference[symbol] != crc:
                errors[name][symbol] = [hex(crc), hex(reference[symbol])]
            if owner == "vmlinux" and name not in protected and symbol not in reference:
                unlisted[name].append(symbol)
    return dict(crc=errors, non_kmi=unlisted, outside_by_provider=outside)


def check_boot(modules, imports, providers, graph):
    sizes = {}
    # Derive closure from the actual depmod metadata, independently of ELF imports.
    dep = {}
    for line in (modules / "modules.dep").read_text().splitlines():
        lhs, rhs = line.split(":")
        dep[Path(lhs).name] = {Path(x).name for x in rhs.split()}
    for filename in ("modules.load", "modules.load.recovery"):
        roots = read_list(modules / filename)
        names = set(full["order"](dep, roots))
        require(names == set(full["order"](graph, roots)), f"Closure berbeda {filename}")
        for name in names:
            weak, crcs = imports[name]
            for symbol, crc in crcs.items():
                if symbol in weak and symbol not in providers:
                    continue
                actual, owner = providers[symbol]
                require(actual == crc and (owner == "vmlinux" or owner in names), (filename, name, symbol))
        sizes[filename] = len(names)
    return sizes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("lab", "work", "single-boot-dir", "provisional", "local-stg", "report"):
        parser.add_argument("--" + opt, required=True, type=Path)
    args = parser.parse_args()
    ws = Path.cwd()
    lab, work, modules = args.lab.resolve(), args.work.resolve(), args.single_boot_dir.resolve()
    require(modules == (work / "stage/rd/lib/modules").resolve(), "Staging berbeda")
    dist = work / "M4-experimental"
    require(digest(args.provisional) == PS6, "STG bukan Gerrit 4468023 PS6")
    ref = abi["load_abi_stg"](args.provisional)
    local = abi["load_abi_stg"](args.local_stg)
    require(ref and local, "STG kosong")
    provenance(ws, lab, work, dist)
    archive = subprocess.check_output(["zstd", "-dc", dist / "initramfs.cpio.zst"])
    runpy.run_path(str(TOOLS / "pack.py"))["check_archive"](archive, work / "stage/rd")
    del archive
    evidence = {}
    verified = single["verify"](lab, work, evidence=evidence)
    require(verified == json.loads((dist / "modules.json").read_text()), "Set M4 berubah")
    files = {name: modules / name for name in verified["sha256"]}
    hashes = full["wrapper_hashes"](work / "out/vmlinux", files, staged=True)
    imports, providers = evidence["imports"], evidence["providers"]
    boot = check_boot(modules, imports, providers, evidence["graph"])
    bzl = lab / "common/bazel/modules_private.bzl"
    protected = abi["load_protected_gki_basenames"](bzl, abi["load_unprotected_gki_mods"](bzl))
    protected &= evidence["signed"]
    gki = full["symbols"](lab / "bazel-bin/common/kernel_aarch64/Module.symvers")
    for sym, (crc, owner) in gki.items():
        if owner + ".ko" in protected:
            require(providers.get(sym) == (crc, owner + ".ko"), f"Ekspor terproteksi {sym}")
    require(all(s in gki and gki[s][0] == c for s, c in local.items()), "STG lokal berbeda")
    allowed = set((lab / "gki/cache/last_build/common/abi_symbollist.raw").read_text().split())
    require(local.keys() == allowed & gki.keys(), "STG lokal tidak lengkap")
    delta = {s: [hex(local[s]), hex(c)] for s, c in ref.items() if s in local and local[s] != c}
    missing = sorted(ref.keys() - local.keys())
    results = compare(imports, providers, protected, ref, allowed)
    checks = dict(pinned_sources=True, vermagic=True, protected_exports=True, boot_closure=True,
                  runtime_closure=True, provisional_crc=not (results["crc"] or delta or missing),
                  trimmed_gki=not results["non_kmi"], load_lists=True)
    results.update(checks=checks, official="NOT RUN", reference="4468023/6", reference_sha256=PS6,
                   local_sha256=digest(args.local_stg), local_symbols=len(local), missing=missing,
                   changed=delta, extra=sorted(local.keys() - ref.keys()), boot=boot,
                   protected=len(protected), wrappers=hashes)
    args.report.write_text(json.dumps(results, sort_keys=True, indent=2) + "\n")
    print("Gerrit 4468023 PS6", checks, "ABI resmi NOT RUN")
    for group in ("crc", "non_kmi"):
        values = results[group]
        print(group, len(values), "modul", sum(map(len, values.values())), "impor",
              len({s for syms in values.values() for s in syms}), "simbol unik")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
