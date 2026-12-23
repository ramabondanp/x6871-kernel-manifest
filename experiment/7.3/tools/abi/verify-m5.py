#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the eight Single Boot checks against active build ABI or Gerrit PS6."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

TOOLS = Path(__file__).resolve().parents[1]
PROFILE = TOOLS.parent
ROOT = PROFILE.parents[1]
single = runpy.run_path(str(TOOLS / "single-boot/verify-single-boot.py"))
reuse = runpy.run_path(str(TOOLS / "single-boot/reuse.py"))
pack = runpy.run_path(str(TOOLS / "single-boot/pack.py"))
full, abi = single["full"], single["abi"]
require, digest = single["require"], single["digest"]
read_list = single["read_list"]
PS6 = "f0498e2f97d950ad30931896a57de0df2d85c55fa701c2055029419f682cb072"
PIN = full["COMMON_PIN"]
SCOPE_FILES = {"x6871.raw", "consumers.tsv"}


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def check_package(dist, *, pin=PIN, lock_path=PROFILE / "full.lock", require_target=True):
    info = pack["read_package_info"](dist, require_target=require_target)
    require(info["profile"] == "M4-experimental" and info["common"] == pin, "Pin M4 berbeda")
    lock = dict(line.split("=", 1) for line in lock_path.read_text().splitlines()
                if line and not line.startswith("#"))
    require((info["kernel_commit"], info["vendor_commit"]) == (lock["commit"], lock["vendor_commit"]),
            "Commit modul berbeda dari full.lock")
    require(info["kernel_dirty_files"] == info["vendor_dirty_files"] == "0", "Sumber modul kotor")
    require(digest(lock_path) == digest(dist / "full.lock"), "Pin modul berbeda")
    return info


def check_relink(info, lab, work, dist):
    pilot = (lab / "single_boot").is_dir()
    if not pilot:
        require("build_flow" not in info and not (dist / "relink.json").exists(),
                "Paket pilot tanpa lab pilot")
        return
    record = lab / "gki/m1/relink.json"
    require(info.get("build_flow") == reuse["FORMAT"] and
            info.get("m3_evidence_sha256") == digest(record) == digest(dist / "relink.json"),
            "Bukti M3 di paket berbeda")
    reuse["source"](lab)
    reuse["verify"](lab)
    reuse["trace"](work)
    out = work / "out"
    gki = lab / "bazel-bin/common/kernel_aarch64"
    for name, exported in ((".config", "kernel_aarch64_dot_config"),
                           ("certs/signing_key.x509", "signing_key.x509"),
                           ("include/config/kernel.release", "include/config/kernel.release"),
                           ("Module.symvers", "Module.symvers")):
        require(not (out / name).samefile(gki / exported) and
                digest(out / name) == digest(gki / exported), f"Input relink berbeda: {name}")
    cert = (dist / "signing_key.x509").read_bytes()
    require(cert and cert == (gki / "signing_key.x509").read_bytes() and
            cert in (dist / "Image").read_bytes(), "Sertifikat M3 tidak tertanam")


def provenance(ws, lab, work, dist):
    info = check_package(dist)
    if "kernelsu_ramdisk_bytes" in info:
        lkm = runpy.run_path(str(TOOLS / "single-boot/kernelsu.py"))
        lkm["verify_boot"](dist / pack["KERNELSU_BOOT_NAME"], info)
    check_relink(info, lab, work, dist)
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
    manifest = PROFILE / "local_manifest-7.3.xml"
    require((dist / "M3.sha256").read_text() == f"{digest(manifest)}  {manifest.name}\n",
            "Checksum manifest M3 berbeda")
    with tempfile.TemporaryDirectory() as tmp:
        def index(*args):
            subprocess.run(["git", *args], cwd=work / "common", check=True,
                           env=dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index")))
        index("read-tree", PIN)
        if not (lab / "single_boot").is_dir():
            index("diff", "--cached", "--quiet", git(lab / "common", "write-tree"))
        for name in m4_patches:
            index("apply", "--cached", m4_series / name)
        index("diff", "--cached", "--quiet", git(work / "common", "write-tree"))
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


def reviewed_scope(folder=None):
    """Load the reviewed X6871 allowlist; trust only the checksum file in Git."""
    folder = PROFILE / "abi/x6871" if folder is None else Path(folder)
    lock = PROFILE / "abi/x6871/SHA256SUMS"
    hashes = {name: sha for sha, name in (line.split() for line in lock.read_text().splitlines())}
    require(set(hashes) == SCOPE_FILES, "Daftar checksum allowlist tidak lengkap")
    for name, expected in hashes.items():
        path = folder / name
        require(path.is_file() and digest(path) == expected, f"Allowlist X6871 hilang atau berubah: {name}")
    names = (folder / "x6871.raw").read_text().splitlines()
    require(names and names == sorted(set(names)), "Allowlist X6871 kosong atau tidak unik")
    return set(names)


def export_map(entries):
    return {name: crc for name, (crc, _) in entries.items()}


def local_scope(kmi, x6871, exports):
    allowed = kmi | x6871
    missing_kmi = sorted(kmi - exports)
    names = sorted(allowed & exports)
    return allowed, names, missing_kmi


def stg_consistent(full_map, exports, local, scope_names, missing_kmi):
    expected = {name: full_map[name] for name in scope_names if name in full_map}
    return not missing_kmi and full_map == exports and local == expected and bool(local)


def rq_layouts(lab, work, modules, imports, protected):
    """Compare runqueue clocks in the relink and the device module link inputs."""
    rq = runpy.run_path(str(TOOLS / "abi/check-rq-layout.py"))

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


def build_full_stg(lab, work, out):
    cache = lab / "gki/cache/last_build/common"
    modules = [Path(row).with_suffix(".ko") for row in (cache / "modules.order").read_text().splitlines()]
    gki = runpy.run_path(str(TOOLS / "build/verify-gki.py"))
    production, kunit = gki["inventory"](lab / "common", lab / "kernel_device_modules-7.3")
    expected = {Path(name).name for name in production + kunit}
    require(len(modules) == len(set(modules)) and {m.name for m in modules} == expected,
            "Modul GKI tidak lengkap")
    require("# CONFIG_TRIM_UNUSED_KSYMS is not set" in (work / "out/.config").read_text().splitlines(),
            "Acuan lokal khusus notrim")
    full_stg = out / "full.stg"
    require(not full_stg.exists() and not full_stg.is_symlink(), f"Keluaran sudah ada {full_stg}")
    stg = Path(os.environ["STG"]).resolve(strict=True)
    subprocess.run([stg, "--files", "*.h", "--output", full_stg, "--elf", work / "out/vmlinux",
                    *modules], cwd=cache, check=True)
    return full_stg, stg


def filter_stg(full_stg, names, candidate, stg):
    require(names, "Cakupan STG lokal kosong")
    require(not candidate.exists() and not candidate.is_symlink(), f"Keluaran sudah ada {candidate}")
    with tempfile.TemporaryDirectory() as tmp:
        scope = Path(tmp) / "abi_symbollist"
        scope.write_text("[abi_symbol_list]\n" + "".join(f"  {name}\n" for name in names))
        subprocess.run([stg, "--symbols", f":{scope}", "--stg", full_stg,
                        "--output", candidate], check=True)
    return candidate


def compare_stg(reference, candidate, short):
    diff = subprocess.run([os.environ["STGDIFF"], "--stg", reference, candidate,
                           "--format", "short", "-o", short])
    if diff.returncode not in (0, 4):
        diff.check_returncode()
    return diff.returncode == 0


def local_checks(stg_ok, results):
    return dict(local_abi=stg_ok and not results["crc"],
                local_imports=not results["non_kmi"])


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("lab", "work", "single-boot-dir", "report"):
        parser.add_argument("--" + opt, required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--local", action="store_true", help="Audit terhadap ABI build full aktif")
    mode.add_argument("--provisional", type=Path)
    parser.add_argument("--local-stg", type=Path, help="Dump arm64 untuk mode PS6")
    parser.add_argument("--previous-stg", type=Path,
                        help="Dump STG build sebelumnya untuk diagnostik mode lokal")
    args = parser.parse_args(argv)
    if args.local:
        if args.local_stg:
            parser.error("--local-stg hanya untuk mode --provisional")
    else:
        if not args.local_stg:
            parser.error("--local-stg wajib pada mode --provisional")
        if args.previous_stg:
            parser.error("--previous-stg hanya untuk mode --local")
    return args


def main():
    args = arguments()
    ws = Path.cwd()
    lab, work, modules = args.lab.resolve(), args.work.resolve(), args.single_boot_dir.resolve()
    require(modules == (work / "stage/rd/lib/modules").resolve(), "Staging berbeda")
    dist = work / "M4-experimental"
    report = args.report.resolve()
    report_dir = report.parent
    require(report_dir.is_dir(), "Direktori laporan belum ada")
    require(not report.exists() and not report.is_symlink(), "Laporan sudah ada")
    previous = None
    if args.local and args.previous_stg:
        previous = args.previous_stg.resolve(strict=True)
        require(previous.is_file(), "STG sebelumnya tidak valid")
        short = report_dir / "short.txt"
        require(not short.exists() and not short.is_symlink(), f"Keluaran sudah ada {short}")
    package_sha = digest(dist / "SHA256SUMS")
    provenance(ws, lab, work, dist)
    diagnostic = None
    if args.local:
        x6871 = reviewed_scope()
        kmi = set((lab / "gki/cache/last_build/common/abi_symbollist.raw").read_text().split())
        require(kmi, "Daftar KMI build kosong")
        full_stg, stg = build_full_stg(lab, work, report_dir)
        full_map = abi["load_abi_stg"](full_stg)
        require(full_map, "STG build kosong")
        allowed, scope_names, missing_kmi = local_scope(kmi, x6871, set(full_map))
        candidate = filter_stg(full_stg, scope_names, report_dir / "candidate.stg", stg)
        local = abi["load_abi_stg"](candidate)
        require(local, "STG lokal kosong")
        gki_exports = export_map(full["symbols"](lab / "bazel-bin/common/kernel_aarch64/Module.symvers"))
        stg_ok = stg_consistent(full_map, gki_exports, local, scope_names, missing_kmi)
        reference = candidate
        ref = local
        if previous:
            same = compare_stg(previous, candidate, report_dir / "short.txt")
            diagnostic = dict(previous_sha256=digest(previous), stgdiff_identical=same,
                              short="short.txt")
    else:
        reference = args.provisional
        require(digest(reference) == PS6, "STG bukan Gerrit 4468023 PS6")
        ref = abi["load_abi_stg"](reference)
        candidate = args.local_stg
        local = abi["load_abi_stg"](candidate)
    require(ref and local, "STG kosong")
    archive = subprocess.check_output(["zstd", "-dc", dist / "initramfs.cpio.zst"])
    pack["check_archive"](archive, work / "stage/rd")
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
    allowed_imports = set((lab / "gki/cache/last_build/common/abi_symbollist.raw").read_text().split())
    if args.local:
        require(allowed == allowed_imports | x6871, "Allowlist berubah selama audit")
        allowed_imports = allowed
        delta = {s: [hex(full_map[s]), hex(gki_exports[s])]
                 for s in full_map.keys() & gki_exports.keys() if full_map[s] != gki_exports[s]}
        missing = sorted(allowed_imports - local.keys())
        extra = sorted(full_map.keys() - gki_exports.keys())
        stg_missing = sorted(gki_exports.keys() - full_map.keys())
    else:
        require(local.keys() == allowed_imports & gki.keys(), "STG lokal tidak lengkap")
        delta = {s: [hex(local[s]), hex(c)] for s, c in ref.items() if s in local and local[s] != c}
        missing = sorted(ref.keys() - local.keys())
        extra = sorted(local.keys() - ref.keys())
        stg_missing = []
    results = compare(imports, providers, protected, ref, allowed_imports)
    checks = dict(pinned_sources=True, vermagic=True, protected_exports=True, boot_closure=True,
                  runtime_closure=True)
    if args.local:
        require(package_sha == digest(dist / "SHA256SUMS"), "Paket berubah selama audit")
        results["package_sha256"] = package_sha
        checks.update(local_checks(stg_ok, results))
        results["rq"] = rq_layouts(lab, work, modules, imports, protected)
        label = f"X6871 build full notrim {PIN[:12]}"
    else:
        checks.update(provisional_crc=not (results["crc"] or delta or missing),
                      trimmed_gki=not results["non_kmi"])
        label = "4468023/6"
    checks["load_lists"] = True
    results.update(checks=checks, official="NOT RUN", reference=label,
                   reference_sha256=digest(full_stg if args.local else reference),
                   local_sha256=digest(candidate), local_symbols=len(local), missing=missing,
                   changed=delta, extra=extra, boot=boot, protected=len(protected), wrappers=hashes)
    if args.local:
        results.update(scope_symbols=len(scope_names), full_symbols=len(full_map),
                       stg_consistent=stg_ok, missing_kmi=missing_kmi, stg_missing=stg_missing,
                       diagnostic=diagnostic)
    args.report.write_text(json.dumps(results, sort_keys=True, indent=2) + "\n")
    print(label if args.local else "Gerrit 4468023 PS6", checks, "ABI resmi NOT RUN")
    if diagnostic is not None:
        state = "identik" if diagnostic["stgdiff_identical"] else "berbeda (tinjau short.txt)"
        print("Diagnostik STG sebelumnya:", state)
    for group in ("crc", "non_kmi"):
        values = results[group]
        print(group, len(values), "modul", sum(map(len, values.values())), "impor",
              len({s for syms in values.values() for s in syms}), "simbol unik")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
