#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the eight Single Boot checks against frozen X6871 ABI or Gerrit PS6."""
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
PIN = "3859d07ba248c7b8bb6f26391665fed28b5983d6"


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
    m4_series = PROFILE / "patches/single-boot"
    m4_patches = [x for x in (m4_series / "series").read_text().splitlines()
                  if x and not x.startswith("#")]
    require(m4_patches, "Seri patch M4 kosong")
    require(info["patch_sha256"] == digest(m4_series / "loader.patch"), "Patch M4 berbeda")
    require((dist / "M4.sha256").is_file()
            and info.get("m4_series_sha256") == digest(dist / "M4.sha256"),
            "Checksum seri M4 berbeda")
    subprocess.run(["sha256sum", "--quiet", "-c", dist / "M4.sha256"], cwd=m4_series, check=True)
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
        for name in m4_patches:
            index("apply", "--cached", m4_series / name)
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


def frozen_reference(folder):
    # Trust the reviewed manifest in Git, never the checksum file in the input directory.
    lock = PROFILE / "abi/x6871/SHA256SUMS"
    hashes = {name: sha for sha, name in (line.split() for line in lock.read_text().splitlines())}
    require(hashes.keys() == {"abi.stg", "abi_symbollist", "consumers.tsv", "x6871.raw"},
            "Daftar checksum M5.3 tidak lengkap")
    for name, expected in hashes.items():
        path = folder / name
        require(path.is_file() and digest(path) == expected, f"Acuan M5.3 hilang atau berubah: {name}")
    ref = abi["load_abi_stg"](folder / "abi.stg")
    require(len(ref) == 3961, "Cakupan M5.3 berbeda")
    return ref


def rq_layouts(lab, work, modules, imports, protected):
    """Compare runqueue clocks in the relink and the device module link inputs."""
    rq = runpy.run_path(str(PROFILE / "check-rq-layout.py"))

    def clocks(path):
        dump = subprocess.check_output(["llvm-dwarfdump", "--name=rq", "--show-children", path],
                                       text=True)
        fields = rq["layout"](dump)
        require(fields.keys() == {"rq", *rq["CLOCKS"]}, f"Layout rq tidak lengkap {path}")
        return fields

    def build_id(path):
        notes = subprocess.check_output(["llvm-readelf", "-n", path], text=True)
        ids = [line.split()[-1] for line in notes.splitlines() if "Build ID:" in line]
        require(len(ids) == 1, f"Build ID tidak unik {path}")
        return ids[0]

    reference = clocks(work / "out/kernel/sched/core.o")
    device = lab / "out_bazel_7.3/m2/device"
    consumers = sorted(name for name, (_, crcs) in imports.items()
                       if "runqueues" in crcs and name not in protected)
    require(consumers, "Tidak ada pemakai runqueues")
    for name in consumers:
        require(build_id(modules / name) == build_id(device / name), f"Build ID berbeda {name}")
        require(clocks((device / name).with_suffix(".o")) == reference, f"Layout rq berbeda {name}")
    return {"fields": reference, "consumers": consumers}


def extract_local(lab, work, folder, out):
    cache = lab / "gki/cache/last_build/common"
    modules = [Path(row).with_suffix(".ko") for row in (cache / "modules.order").read_text().splitlines()]
    require(len(modules) == len(set(modules)) == 130, "Modul GKI tidak lengkap")
    require("# CONFIG_TRIM_UNUSED_KSYMS is not set" in (work / "out/.config").read_text().splitlines(),
            "Acuan lokal khusus notrim")
    full_stg, candidate = out / "full.stg", out / "candidate.stg"
    for path in (full_stg, candidate, out / "short.txt"):
        require(not path.exists() and not path.is_symlink(), f"Keluaran sudah ada {path}")
    stg = Path(os.environ["STG"]).resolve(strict=True)
    subprocess.run([stg, "--files", "*.h", "--output", full_stg, "--elf", work / "out/vmlinux",
                    *modules], cwd=cache, check=True)
    subprocess.run([stg, "--symbols", f":{folder / 'abi_symbollist'}", "--stg", full_stg,
                    "--output", candidate], check=True)
    return candidate


def compare_stg(reference, candidate, short):
    diff = subprocess.run([os.environ["STGDIFF"], "--stg", reference, candidate,
                           "--format", "short", "-o", short])
    if diff.returncode not in (0, 4):
        diff.check_returncode()
    return diff.returncode == 0


def local_checks(ref, local, results, identical):
    return dict(local_abi=identical and local == ref and not results["crc"],
                local_imports=not results["non_kmi"])


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("lab", "work", "single-boot-dir", "report"):
        parser.add_argument("--" + opt, required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--provisional", type=Path)
    mode.add_argument("--local-reference", type=Path, help="Direktori acuan beku M5.3")
    parser.add_argument("--local-stg", type=Path, help="Dump arm64 untuk mode PS6")
    args = parser.parse_args(argv)
    if bool(args.provisional) != bool(args.local_stg):
        parser.error("--local-stg hanya untuk dan wajib pada mode --provisional")
    return args


def main():
    args = arguments()
    ws = Path.cwd()
    lab, work, modules = args.lab.resolve(), args.work.resolve(), args.single_boot_dir.resolve()
    require(modules == (work / "stage/rd/lib/modules").resolve(), "Staging berbeda")
    dist = work / "M4-experimental"
    if args.local_reference:
        folder = args.local_reference.resolve()
        reference = folder / "abi.stg"
        ref = frozen_reference(folder)
        require(not args.report.resolve().is_relative_to(folder), "Pisahkan laporan dari acuan")
        require(not args.report.exists() and not args.report.is_symlink(), "Laporan sudah ada")
    else:
        reference = args.provisional
        require(digest(reference) == PS6, "STG bukan Gerrit 4468023 PS6")
        ref = abi["load_abi_stg"](reference)
    provenance(ws, lab, work, dist)
    candidate = (extract_local(lab, work, folder, args.report.resolve().parent)
                 if args.local_reference else args.local_stg)
    local = abi["load_abi_stg"](candidate)
    require(ref and local, "STG kosong")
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
    if args.local_reference:
        require(ref == frozen_reference(folder), "Acuan berubah selama audit")
        allowed = set(ref)
        identical = compare_stg(reference, candidate, args.report.parent / "short.txt")
    else:
        require(local.keys() == allowed & gki.keys(), "STG lokal tidak lengkap")
    delta = {s: [hex(local[s]), hex(c)] for s, c in ref.items() if s in local and local[s] != c}
    missing = sorted(ref.keys() - local.keys())
    results = compare(imports, providers, protected, ref, allowed)
    checks = dict(pinned_sources=True, vermagic=True, protected_exports=True, boot_closure=True,
                  runtime_closure=True)
    if args.local_reference:
        checks.update(local_checks(ref, local, results, identical))
        results["stg_identical"] = identical
        results["rq"] = rq_layouts(lab, work, modules, imports, protected)
        label = "X6871 M5.3 notrim"
    else:
        checks.update(provisional_crc=not (results["crc"] or delta or missing),
                      trimmed_gki=not results["non_kmi"])
        label = "4468023/6"
    checks["load_lists"] = True
    results.update(checks=checks, official="NOT RUN", reference=label, reference_sha256=digest(reference),
                   local_sha256=digest(candidate), local_symbols=len(local), missing=missing,
                   changed=delta, extra=sorted(local.keys() - ref.keys()), boot=boot,
                   protected=len(protected), wrappers=hashes)
    args.report.write_text(json.dumps(results, sort_keys=True, indent=2) + "\n")
    print(label if args.local_reference else "Gerrit 4468023 PS6", checks, "ABI resmi NOT RUN")
    for group in ("crc", "non_kmi"):
        values = results[group]
        print(group, len(values), "modul", sum(map(len, values.values())), "impor",
              len({s for syms in values.values() for s in syms}), "simbol unik")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
