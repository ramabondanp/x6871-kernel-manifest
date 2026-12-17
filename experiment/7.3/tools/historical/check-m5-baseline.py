#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Validate the frozen M5.2 evidence, independently of candidate builds."""
import argparse
import hashlib
import runpy
from pathlib import Path

PROFILE = Path(__file__).resolve().parents[2]
load_stg = runpy.run_path(str(PROFILE.parents[1] / "tools/verify-kmi-abi.py"))["load_abi_stg"]


def check_hashes(root):
    for line in (Path(__file__).with_name("abi-m5.sha256")).read_text().splitlines():
        if line.startswith("#"):
            continue
        expected, name = line.split()
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"SHA-256 berbeda: {name}")


def read_exports(path, provider=None):
    exports = {}
    for line in path.read_text().splitlines():
        crc, name, source, *_ = line.split()
        if provider is None or source == provider:
            if name in exports:
                raise ValueError(f"{path}: duplikat {name}")
            exports[name] = int(crc, 16)
    return exports


def check_dump(folder):
    symvers = folder / "Module.symvers"
    full = load_stg(folder / "abi-full.stg")
    filtered = load_stg(folder / "abi.stg")
    names = set((folder / "abi_symbollist.raw").read_text().split())
    if full != read_exports(symvers):
        raise ValueError(f"{folder}: ABI lengkap berbeda dari Module.symvers")
    if filtered.keys() != names or not filtered.items() <= full.items():
        raise ValueError(f"{folder}: ABI tersaring tidak konsisten")
    if folder.name == "m4":
        if read_exports(symvers, "vmlinux") != read_exports(folder / "vmlinux.symvers"):
            raise ValueError("Ekspor vmlinux berubah saat relink M4")
    print(f"{folder.name}: {len(full)} ekspor, {len(filtered)} simbol KMI")
    return full, filtered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    root = parser.parse_args().baseline
    check_hashes(root)
    before, base = check_dump(root / "m1")
    after, current = check_dump(root / "m4")
    if not before.keys() <= after.keys() or base.keys() != current.keys():
        raise ValueError("Ekspor hilang atau cakupan KMI berubah")
    changed = {key for key in before if before[key] != after[key]}
    print(f"notrim: {len(after) - len(before)} tambahan, {len(changed)} CRC berubah")
    for name in sorted(changed & base.keys()):
        print(f"{name} {base[name]:#010x} -> {current[name]:#010x}")


if __name__ == "__main__":
    main()
