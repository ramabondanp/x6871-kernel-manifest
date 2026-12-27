#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Periksa hasil build GKI dan simpan daftar modul produksinya."""

import argparse
import ast
import hashlib
from pathlib import Path
import re
import subprocess

TREE = "kernel_device_modules-7.3"


def lists(path):
    """Read literal lists only. Never evaluate Starlark functions or select()."""
    return {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in ast.parse(path.read_text()).body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.List)
        and isinstance(node.targets[0], ast.Name)
    }


def inventory(common, device):
    data = lists(common / "bazel/modules_private.bzl")
    production = (data["_COMMON_GKI_MODULES_LIST"] + data["_ARM64_GKI_MODULES_LIST"]
                  + data["_RUST_GKI_MODULES_LIST"])
    kunit = (data["_KUNIT_FRAMEWORK_MODULES"] + data["_KUNIT_COMMON_MODULES_LIST"]
             + data["_KUNIT_CLK_MODULES_LIST"] + data.get("_KUNIT_OF_MODULES_LIST", [])
             + data["_KUNIT_RUST_MODULES_LIST"])
    mgk = lists(device / "kernel/kleaf/gki_modules_7.3.bzl")["GKI_MODULES"]
    # Compare membership here. The load order comes from system_dlkm.modules.load.
    if not production or sorted(mgk) != sorted(production):
        raise ValueError("Daftar produksi MGK berbeda dari common arm64")
    names = [Path(mod).name for mod in production + kunit]
    if len(names) != len(set(names)):
        raise ValueError("Nama modul ganda dalam daftar produksi atau KUnit")
    return production, kunit


def check_modules(kernel, order, release, production, kunit):
    # Keep the build order for loading. The declared lists only define membership.
    order = [Path(row).with_suffix(".ko").as_posix() for row in order]
    if sorted(order) != sorted(production + kunit):
        raise ValueError("Modul hasil build berbeda dari daftar produksi dan KUnit")
    for mod in production:
        data = (kernel / mod).read_bytes()
        if b"vermagic=" + release.encode() + b" " not in data:
            raise ValueError(f"vermagic tidak cocok pada {mod}")
        if not data.endswith(b"~Module signature appended~\n"):
            raise ValueError(f"Trailer tanda tangan hilang pada {mod}")
    return [mod for mod in order if mod in set(production)]


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def verify(lab):
    common, kernel = lab / "common", lab / "gki"
    release = (kernel / "include/config/kernel.release").read_text().strip()
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=common, text=True).strip()
    if not re.fullmatch(r"7\.3\.\d+-android18-0-g" + sha[:12] + "-x6871-rama982-4k", release):
        raise ValueError(f"kernel.release tidak sesuai dengan common 7.3 KMI 0 ({release})")
    image, elf, sym = (kernel / name for name in ("Image", "vmlinux", "Module.symvers"))
    with image.open("rb") as f:
        header = f.read(64)
    with elf.open("rb") as f:
        ident = f.read(20)
    if header[56:60] != b"ARM\x64" or (header[24] & 7) != 2:
        raise ValueError("Image bukan arm64 little-endian 4 KiB")
    if ident[:6] != b"\x7fELF\x02\x01" or ident[18:20] != b"\xb7\0":
        raise ValueError("vmlinux bukan ELF64 AArch64")
    symbols = sym.read_text().splitlines()
    if not symbols or not all(re.match(r"^0x[0-9a-f]{8}\t\S+\t\S+\t", row) for row in symbols):
        raise ValueError("Module.symvers kosong atau tidak valid")
    prod, kunit = inventory(common, lab / TREE)
    order = check_modules(kernel, (lab / "kernel/modules.order").read_text().splitlines(),
                          release, prod, kunit)
    dlkm = kernel / "system_dlkm.modules.load"
    dlkm.write_text("".join(f"kernel/{mod}\n" for mod in order))
    dest = lab / "evidence"
    dest.mkdir(exist_ok=True)
    hashes = [f"{digest(path)}  {path.relative_to(lab)}" for path in (image, elf, sym, dlkm)]
    (dest / "modules-production.txt").write_text("".join(f"{m}\n" for m in order))
    (dest / "SHA256SUMS").write_text("\n".join(hashes) + "\n")
    print(f"{release}: {len(symbols)} ekspor, {len(order)} modul produksi, {len(kunit)} KUnit")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    args = parser.parse_args()
    try:
        verify(args.lab.resolve())
    except (KeyError, OSError, SyntaxError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Gagal memeriksa GKI: {exc}\n")
