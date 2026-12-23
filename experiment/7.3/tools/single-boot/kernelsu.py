# SPDX-License-Identifier: GPL-2.0-only
"""Compile and verify the outer Single Boot LKM against the final M4 kernel."""
import hashlib
import os
from pathlib import Path
import runpy
import stat
import struct
import subprocess

PIN = "803701fe8f6f89320c598dad5fdf0525e3700efc"
HERE = Path(__file__).resolve().parent


def ramdisk_parts(data):
    """Parse the pinned newc template without extracting paths or running init."""
    pos = 0
    for name in (b"init\0", b"kernelsu.ko\0", b"TRAILER!!!\0"):
        header = data[pos:pos + 110]
        if len(header) != 110 or header[:6] != b"070701":
            raise ValueError("Header ramdisk KernelSU tidak valid")
        fields = [int(header[i:i+8], 16) for i in range(6, 110, 8)]
        start = (pos + 110 + fields[11] + 3) & ~3
        end = start + fields[6]
        if data[pos+110:pos+110+fields[11]] != name or end > len(data):
            raise ValueError("Isi ramdisk KernelSU berbeda")
        if name == b"TRAILER!!!\0":
            if fields[6] or any(data[start:]):
                raise ValueError("Trailer ramdisk KernelSU tidak valid")
            return
        if not stat.S_ISREG(fields[1]) or fields[2:4] != [0, 0] or not fields[6]:
            raise ValueError("Metadata ramdisk KernelSU tidak valid")
        yield pos, start, end
        pos = (end + 3) & ~3


def replace_module(data, module):
    _, (pos, start, end) = ramdisk_parts(data)
    result = (data[:pos+54] + b"%08x" % len(module) + data[pos+62:start] +
              module + bytes(-len(module) % 4) + data[(end+3) & ~3:].rstrip(b"\0") + b"\0")
    return result + bytes(-len(result) % 512)


def validate(module, release):
    if b"\0vermagic=" + release.encode() + b" " not in module:
        raise ValueError("Vermagic KernelSU berbeda dari M4")


def build(lab, work, tmp, template, release):
    out = work / "out"
    if (out / "include/config/kernel.release").read_text().strip() != release:
        raise ValueError("Rilis kernel M4 tidak cocok")
    bundled = HERE.parents[1] / "ramdisk/kernelsu-ramdisk-7.3.lz4"
    if template == bundled:
        subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=template.parent, check=True)
    subprocess.run([HERE / "build-lkm.sh", lab, work, tmp, PIN, os.getenv("JOBS", "4")], check=True)
    module = (tmp / "kernelsu.ko").read_bytes()
    validate(module, release)
    layout = runpy.run_path(str(HERE / "lkm_layout.py"))
    kernel, lkm = [layout["layouts"]((tmp / f"{key}.btf").read_bytes()) for key in ("kernel", "module")]
    shared = layout["compare"](kernel, lkm)
    private = len(lkm) - shared
    original = subprocess.check_output(["lz4", "-dc", template])
    raw = replace_module(original, module)
    ramdisk = tmp / "kernelsu.lz4"
    ramdisk.write_bytes(subprocess.check_output(["lz4", "-l", "-9", "-c"], input=raw))
    if subprocess.check_output(["lz4", "-dc", ramdisk]) != raw:
        raise ValueError("Ramdisk KernelSU gagal diverifikasi")
    print(f"[KernelSU] {PIN} {release} layout={shared}, hanya modul={private}", flush=True)
    return ramdisk, dict(kernelsu_commit=PIN, kernelsu_module_sha256=hashlib.sha256(module).hexdigest(),
                         kernelsu_layouts=shared, kernelsu_module_only=private)


def verify_boot(image, info):
    """Recheck the installed module, independent of the build directory."""
    if info.get("kernelsu_commit") != PIN or int(info.get("kernelsu_layouts", 0)) <= 0:
        raise ValueError("Bukti build KernelSU tidak sesuai")
    with image.open("rb") as stream:
        magic, kernel_size, size = struct.unpack("<8sII", stream.read(16))
        if magic != b"ANDROID!" or size != int(info["kernelsu_ramdisk_bytes"]):
            raise ValueError("Header boot KernelSU tidak cocok")
        stream.seek(4096 + ((kernel_size + 4095) & ~4095))
        compressed = stream.read(size)
    if hashlib.sha256(compressed).hexdigest() != info["kernelsu_ramdisk_sha256"]:
        raise ValueError("Hash ramdisk KernelSU berbeda")
    data = subprocess.check_output(["lz4", "-dc"], input=compressed)
    _, (_, start, end) = ramdisk_parts(data)
    module = data[start:end]
    if hashlib.sha256(module).hexdigest() != info["kernelsu_module_sha256"]:
        raise ValueError("Hash modul KernelSU berbeda")
    validate(module, info["kernel_release"])
