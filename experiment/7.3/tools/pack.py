#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build and unpack a local M4 image. Publish only verified artifacts."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile

PROFILE = Path(__file__).resolve().parents[1]
TOOLS = Path.cwd() / "prebuilts/kernel-build-tools/linux_musl-x86/bin"
MIB = 1024 * 1024


def check(value, why):
    if not value:
        raise ValueError(why)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive_files(data):
    """Yield validated newc entries without extracting untrusted paths."""
    offset = 0
    seen = set()
    while True:
        header = data[offset:offset + 110]
        check(header[:6] == b"070701" and len(header) == 110, "Header newc")
        fields = [int(header[i:i + 8], 16) for i in range(6, 110, 8)]
        size, length = fields[6], fields[11]
        offset += 110
        raw = data[offset:offset + length]
        check(raw.endswith(b"\0"), "Nama newc")
        name = raw[:-1].decode()
        offset = (offset + length + 3) & ~3
        if name == "TRAILER!!!":
            check(not size and not any(data[offset:]), "Trailer newc")
            break
        module = (name.startswith("lib/modules/") and name.count("/") == 2
                  and name.split("/")[-1] not in ("", ".", ".."))
        check(name not in seen and (name in ("lib", "lib/modules") or module), f"Entri newc {name}")
        seen.add(name)
        check(fields[2:4] == [0, 0] and offset + size <= len(data), name)
        if stat.S_ISDIR(fields[1]):
            check(not size, name)
            yield name, None
        else:
            check(stat.S_ISREG(fields[1]), name)
            yield name, data[offset:offset + size]
        offset = (offset + size + 3) & ~3


def check_archive(data, root):
    seen = set()
    for name, payload in archive_files(data):
        path = root / name
        check(not path.is_symlink(), name)
        check(path.is_dir() if payload is None else path.read_bytes() == payload, name)
        seen.add(name)
    check(seen == {str(f.relative_to(root)) for f in root.rglob("*")}, "Isi newc tidak lengkap")


def pack(lab, work, raw_limit, boot_limit):
    out = work / "out"
    image = out / "arch/arm64/boot/Image"
    compressed = image.with_suffix(".lz4")
    archive = work / "initramfs.cpio.zst"
    modules = work / "stage/rd/lib/modules"
    report = json.loads((work / "modules.json").read_text())
    check(0 < image.stat().st_size <= raw_limit * MIB, "Image di luar batas profil")
    check(report["sha256"] == {f.name: sha(f) for f in modules.glob("*.ko")}, "Modul berubah")
    payload = subprocess.check_output(["zstd", "-dc", archive])
    check_archive(payload, work / "stage/rd")
    raw = image.read_bytes()
    check(archive.read_bytes() in raw, "Initramfs tidak tertanam")
    check(subprocess.check_output(["lz4", "-dc", compressed]) == raw, "Image.lz4 berbeda")
    check(raw[56:60] == b"ARM\x64" and (struct.unpack_from("<Q", raw, 24)[0] >> 1) & 3 == 1,
          "Header Image arm64 4 KiB")
    del raw, payload
    dest = work / "M4-experimental"
    check(not dest.exists(), "Tujuan sudah ada")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        tmp = Path(tmp)
        dist = tmp / "dist"
        dist.mkdir()
        boot = dist / "boot.img"
        subprocess.run([TOOLS / "mkbootimg", "--header_version", "4", "--kernel", compressed,
                        "-o", boot], check=True)
        unpadded = boot.stat().st_size
        check(unpadded < boot_limit * MIB, "boot.img terlalu besar")
        avb = TOOLS / "avbtool"
        subprocess.run([avb, "add_hash_footer", "--image", boot, "--partition_name", "boot",
                        "--partition_size", str(boot_limit * MIB), "--hash_algorithm", "sha256"], check=True)
        check(boot.stat().st_size == boot_limit * MIB, "Ukuran partisi")
        avb_report = subprocess.check_output([avb, "verify_image", "--image", boot], text=True)
        header = subprocess.check_output([TOOLS / "unpack_bootimg", "--boot_img", boot,
                                          "--out", tmp / "unpacked"], text=True)
        check("boot image header version: 4" in header and "ramdisk size: 0" in header, header)
        check(sha(tmp / "unpacked/kernel") == sha(compressed), "Kernel hasil unpack berbeda")
        (dist / "verify.txt").write_text(avb_report + "\n" + header)
        for path in (image, compressed, archive, work / "modules.json", lab / "manifest.xml",
                     lab / "revisions", lab / "full.lock", out / ".config", out / "certs/signing_key.x509",
                     out / "vmlinux.symvers", lab / "out_bazel_7.3/m2/abi.json",
                     lab / "out_bazel_7.3/m2/cfi.txt"):
            shutil.copyfile(path, dist / path.name)
        shutil.copyfile(lab / "SHA256SUMS", dist / "M3.sha256")
        m4_series = PROFILE / "patches/single-boot"
        m4_files = ["series"] + [x for x in (m4_series / "series").read_text().splitlines()
                                 if x and not x.startswith("#")]
        check(len(m4_files) > 1, "Seri patch M4 kosong")
        (dist / "M4.sha256").write_text("".join(f"{sha(m4_series / f)}  {f}\n" for f in m4_files))
        common, device, vendor = (lab / "revisions").read_text().splitlines()
        info = dict(profile="M4-experimental", official_abi="NOT RUN", device_test="NOT RUN",
                    kernel_release=report["release"], common=common, kernel_commit=device,
                    vendor_commit=vendor, kernel_dirty_files=0, vendor_dirty_files=0,
                    patch_sha256=sha(m4_series / "loader.patch"),
                    m4_series_sha256=sha(dist / "M4.sha256"),
                    image_bytes=image.stat().st_size, lz4_bytes=compressed.stat().st_size,
                    initramfs_bytes=archive.stat().st_size, boot_unpadded_bytes=unpadded,
                    boot_bytes=boot.stat().st_size, boot_md5=hashlib.md5(boot.read_bytes()).hexdigest())
        boot.rename(dist / "boot-single-7.3-experimental-rama982.img")
        (dist / ".buildinfo").write_text("".join(f"{k}={v}\n" for k, v in info.items()))
        sums = "".join(f"{sha(f)}  {f.name}\n" for f in sorted(dist.iterdir()))
        (dist / "SHA256SUMS").write_text(sums)
        subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=dist, check=True)
        dist.rename(dest)
    print(dest, info)


if __name__ == "__main__":
    pack(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
