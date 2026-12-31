#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Pack both boot images, unpack them again and publish only verified files."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build.patches import patch_files
from helpers import PROFILE, digest, require
from image import kernelsu

TOOLCHAIN = Path.cwd() / "toolchain/bin"
MIB = 1024 * 1024


def archive_files(data):
    """Yield validated newc entries without extracting untrusted paths."""
    offset = 0
    seen = set()
    while True:
        header = data[offset:offset + 110]
        require(header[:6] == b"070701" and len(header) == 110, "Header newc")
        fields = [int(header[i:i + 8], 16) for i in range(6, 110, 8)]
        size, length = fields[6], fields[11]
        offset += 110
        raw = data[offset:offset + length]
        require(raw.endswith(b"\0"), "Nama newc")
        name = raw[:-1].decode()
        offset = (offset + length + 3) & ~3
        if name == "TRAILER!!!":
            require(not size and not any(data[offset:]), "Trailer newc")
            break
        module = (name.startswith("lib/modules/") and name.count("/") == 2
                  and name.split("/")[-1] not in ("", ".", ".."))
        require(name not in seen and (name in ("lib", "lib/modules") or module), f"Entri newc {name}")
        seen.add(name)
        require(fields[2:4] == [0, 0] and offset + size <= len(data), name)
        if stat.S_ISDIR(fields[1]):
            require(not size, name)
            yield name, None
        else:
            require(stat.S_ISREG(fields[1]), name)
            yield name, data[offset:offset + size]
        offset = (offset + size + 3) & ~3


def check_archive(data, root):
    seen = set()
    for name, payload in archive_files(data):
        path = root / name
        require(not path.is_symlink(), name)
        require(path.is_dir() if payload is None else path.read_bytes() == payload, name)
        seen.add(name)
    require(seen == {str(f.relative_to(root)) for f in root.rglob("*")}, "Isi newc tidak lengkap")


KERNELSU_RAMDISK = PROFILE / "ramdisk/kernelsu-ramdisk-7.3.lz4"
BASE_BOOT_NAME = "boot.img"
KERNELSU_BOOT_NAME = "boot-ksu.img"
TARGET_FILE = PROFILE / "firmware.env"
TARGET_NOTE_NAME = "TARGET-FIRMWARE.txt"
TARGET_KEYS = ("device", "product", "model", "firmware_target", "firmware_build",
               "firmware_op", "firmware_incremental")
PARTITIONS = ("system", "vendor", "odm", "product", "system_ext",
              "vendor_dlkm", "odm_dlkm", "system_dlkm")
CONFIG_KEYS = (*TARGET_KEYS, "security_patch", "boot_security_patch",
               *(f"partition_{x}" for x in PARTITIONS),
               "boot_only_version", "boot_only_incremental")


def parse_firmware_build(value):
    match = re.fullmatch(r"([^-]+)-(.+)\(([A-Z0-9]+)\)", value)
    require(match, f"Format build id firmware tidak valid: {value}")
    model, version, op = match.groups()
    target = re.fullmatch(r"([0-9]+)(SP[0-9]+)", version.rsplit(".", 1)[-1])
    require(target, f"Target firmware tidak dikenali pada build id: {value}")
    return dict(model=model, target=target.group(1) + target.group(2), op=op)


def read_config(path=None):
    config = Path(TARGET_FILE if path is None else path)
    require(config.is_file(), f"Profil firmware tidak ditemukan: {config.name}")
    values = dict(row.split("=", 1) for row in config.read_text().splitlines()
                  if row and not row.startswith("#"))
    missing = [key for key in CONFIG_KEYS if not values.get(key)]
    require(not missing, f"Metadata target profil hilang: {', '.join(missing)}")
    target_fields = {key: values[key] for key in CONFIG_KEYS}
    parsed = parse_firmware_build(target_fields["firmware_build"])
    require(parsed["target"] == target_fields["firmware_target"] and
          parsed["op"] == target_fields["firmware_op"] and
          target_fields["product"].rsplit("-", 1)[-1] == parsed["model"] and
          target_fields["model"].endswith(parsed["model"]),
          "Metadata target profil tidak konsisten")
    return target_fields


def read_target(path=None):
    config = read_config(path)
    return {key: config[key] for key in TARGET_KEYS}


def check_target(info, *, target=None):
    target = read_target() if target is None else target
    missing = [key for key in TARGET_KEYS if not info.get(key)]
    require(not missing, f"Metadata target paket hilang: {', '.join(missing)}")
    for key in ("device", "product", "model"):
        require(info[key] == target[key], f"Perangkat paket salah: {key}={info[key]}")
    for key in ("firmware_target", "firmware_build", "firmware_op", "firmware_incremental"):
        require(info[key] == target[key], f"Target firmware paket berbeda: {key}={info[key]}")
    parsed = parse_firmware_build(info["firmware_build"])
    require(parsed["target"] == info["firmware_target"] and
          parsed["op"] == info["firmware_op"],
          "Metadata target paket tidak konsisten")
    return target


def target_note(info):
    return (
        "Target firmware: {firmware_target}\n"
        "Build ID: {firmware_build}\n"
        "Perangkat: {device} / {product} / {model}\n"
        "Varian yang didukung: standar dan KernelSU\n\n"
        "Disarankan memperbarui firmware lengkap ke {firmware_target} sebelum memasang image.\n"
        "Firmware 16.3.0.155 hanya untuk uji boot. Fungsi perangkat belum diuji di sana.\n"
        "Verifikasi paket tidak membuktikan versi firmware ponsel. Pemasangan manual\n"
        "lewat fastboot tidak menjalankan pemeriksaan host; jalankan pemeriksaan\n"
        "pra-instalasi terhadap perangkat atau bukti firmware yang cocok slot aktif.\n"
    ).format(**info)


BOOT_PATCH_PROP = "com.android.build.boot.security_patch"


def pack_boot_image(compressed, boot, boot_limit, unpack_dir, ramdisk=None):
    staged = unpack_dir.parent / f"{unpack_dir.name}-stage"
    staged.mkdir()
    img = staged / "boot.img"
    cmd = [TOOLCHAIN / "mkbootimg", "--header_version", "4", "--kernel", compressed, "-o", img]
    if ramdisk is not None:
        cmd.extend(["--ramdisk", ramdisk])
    subprocess.run(cmd, check=True)
    unpadded = img.stat().st_size
    require(unpadded < boot_limit * MIB, "boot.img terlalu besar")
    avb = TOOLCHAIN / "avbtool"
    # The bootloader passes this date to KeyMint. Without it the level is 0 and
    # KeyMint rejects /data keys that were used with the stock boot image.
    patch_level = read_config()["boot_security_patch"]
    require(re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])", patch_level),
            f"boot_security_patch tidak valid: {patch_level}")
    # avbtool picks a random salt by default. Derive it from the kernel instead.
    subprocess.run([avb, "add_hash_footer", "--image", img, "--partition_name", "boot",
                    "--partition_size", str(boot_limit * MIB), "--hash_algorithm", "sha256",
                    "--salt", digest(compressed),
                    "--prop", f"{BOOT_PATCH_PROP}:{patch_level}"], check=True)
    require(img.stat().st_size == boot_limit * MIB, "Ukuran partisi")
    avb_report = subprocess.check_output([avb, "verify_image", "--image", img], text=True)
    avb_info = subprocess.check_output([avb, "info_image", "--image", img], text=True)
    require(f"Prop: {BOOT_PATCH_PROP} -> '{patch_level}'" in avb_info, avb_info)
    header = subprocess.check_output([TOOLCHAIN / "unpack_bootimg", "--boot_img", img,
                                      "--out", unpack_dir], text=True)
    expected_rd = 0 if ramdisk is None else ramdisk.stat().st_size
    require("boot image header version: 4" in header and f"ramdisk size: {expected_rd}" in header, header)
    require(digest(unpack_dir / "kernel") == digest(compressed), "Kernel hasil unpack berbeda")
    if ramdisk is not None:
        require(digest(unpack_dir / "ramdisk") == digest(ramdisk), "Ramdisk hasil unpack berbeda")
    shutil.move(str(img), str(boot))
    return unpadded, avb_report + "\n" + header


def write_checksums(dist):
    sums = "".join(f"{digest(f)}  {f.name}\n" for f in sorted(dist.iterdir()) if f.name != "SHA256SUMS")
    (dist / "SHA256SUMS").write_text(sums)
    subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=dist, check=True)


def verify_checksums(dist):
    files = list(dist.iterdir())
    require(all(p.is_file() and not p.is_symlink() for p in files), "Berkas paket tidak valid")
    listed = []
    for row in (dist / "SHA256SUMS").read_text().splitlines():
        match = re.fullmatch(r"[0-9a-f]{64}  ([^/]+)", row)
        require(match, "Format SHA256SUMS tidak valid")
        listed.append(match[1])
    actual = sorted(p.name for p in files if p.name != "SHA256SUMS")
    require(sorted(listed) == actual, "Isi paket berbeda dari SHA256SUMS")
    subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=dist, check=True)


def read_package_info(dist, *, require_target=True):
    verify_checksums(dist)
    info = dict(line.split("=", 1) for line in (dist / ".buildinfo").read_text().splitlines())
    record = dist / "relink.json"
    if record.exists() or "relink_sha256" in info:
        require(record.is_file() and info.get("relink_sha256") == digest(record),
              "Bukti kernel di paket tidak valid")
    expected = {BASE_BOOT_NAME}
    if any(key.startswith("kernelsu_") for key in info):
        expected.add(KERNELSU_BOOT_NAME)
    images = {p.name for p in dist.glob("*.img")}
    require(images == expected, f"Image boot berbeda dari .buildinfo: {sorted(images ^ expected)}")
    size = int(info.get("boot_bytes", 0))
    for name in expected:
        require(size > 0 and (dist / name).stat().st_size == size, f"Ukuran {name} tidak valid")
    if require_target:
        check_target(info)
        note = dist / TARGET_NOTE_NAME
        require(note.is_file() and note.read_text() == target_note(info),
              "Catatan distribusi target hilang atau berbeda")
    return info


def publish(dist, dest):
    if dest.is_symlink():
        raise ValueError("Symlink pada tujuan paket")
    if not dest.exists():
        dist.rename(dest)
        return
    require((dest / ".buildinfo").is_file(), f"Isi {dest} bukan paket image")
    # Only replace the exact prior distribution. Never discard unrelated files.
    verify_checksums(dest)
    previous = dist.parent / "previous"
    dest.rename(previous)
    try:
        dist.rename(dest)
    except BaseException:
        previous.rename(dest)
        raise


def prepare_lkm(lab, work, tmp, info):
    ramdisk, metadata = kernelsu.build(lab.resolve(), work.resolve(), tmp.resolve(),
                                       KERNELSU_RAMDISK, info["kernel_release"])
    info.update(metadata)
    return ramdisk


def pack(lab, work, raw_limit, boot_limit):
    require((work / ".cache-pending.json").is_file(), "Cache image belum divalidasi")
    target = read_target()
    out = work / "out"
    image = out / "arch/arm64/boot/Image"
    compressed = image.with_suffix(".lz4")
    archive = work / "initramfs.cpio.zst"
    modules = work / "stage/rd/lib/modules"
    report = json.loads((work / "modules.json").read_text())
    require(0 < image.stat().st_size <= raw_limit * MIB, "Image di luar batas profil")
    require(report["sha256"] == {f.name: digest(f) for f in modules.glob("*.ko")}, "Modul berubah")
    payload = subprocess.check_output(["zstd", "-dc", archive])
    check_archive(payload, work / "stage/rd")
    raw = image.read_bytes()
    require(archive.read_bytes() in raw, "Initramfs tidak tertanam")
    require(subprocess.check_output(["lz4", "-dc", compressed]) == raw, "Image.lz4 berbeda")
    require(raw[56:60] == b"ARM\x64" and (struct.unpack_from("<Q", raw, 24)[0] >> 1) & 3 == 1,
          "Header Image arm64 4 KiB")
    del raw, payload
    dest = work / "dist"
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        tmp = Path(tmp)
        dist = tmp / "dist"
        dist.mkdir()
        boot = dist / BASE_BOOT_NAME
        unpadded, verify_text = pack_boot_image(compressed, boot, boot_limit, tmp / "unpacked")
        (dist / "verify.txt").write_text(verify_text)
        for path in (image, compressed, archive, work / "modules.json", lab / "revisions",
                     lab / "full.lock", lab / "toolchain.lock", out / ".config", out / "certs/signing_key.x509",
                     out / "vmlinux.symvers", lab / "modules/abi.json",
                     lab / "modules/cfi.txt"):
            shutil.copyfile(path, dist / path.name)
        patches = patch_files(PROFILE / "patches/single-boot")
        require(len(patches) > 1, "Seri patch Single Boot kosong")
        (dist / "patches.sha256").write_text("".join(f"{digest(f)}  {f.name}\n" for f in patches))
        common, device, vendor = (lab / "revisions").read_text().splitlines()
        info = dict(official_abi="NOT RUN", device_test="NOT RUN",
                    packed_utc=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M"),
                    **target, kernel_release=report["release"], common=common,
                    kernel_commit=device, vendor_commit=vendor,
                    kernel_dirty_files=0, vendor_dirty_files=0,
                    patches_sha256=digest(dist / "patches.sha256"),
                    image_bytes=image.stat().st_size, lz4_bytes=compressed.stat().st_size,
                    initramfs_bytes=archive.stat().st_size, boot_unpadded_bytes=unpadded,
                    boot_bytes=boot.stat().st_size, boot_md5=hashlib.md5(boot.read_bytes()).hexdigest())
        record = lab / "evidence/relink.json"
        shutil.copyfile(record, dist / record.name)
        info.update(relink_sha256=digest(record))
        ramdisk = prepare_lkm(lab, work, tmp, info)
        ksu_boot = dist / KERNELSU_BOOT_NAME
        ksu_unpadded, ksu_verify = pack_boot_image(
            compressed, ksu_boot, boot_limit, tmp / "unpacked-ksu", ramdisk=ramdisk)
        (dist / "verify-kernelsu.txt").write_text(ksu_verify)
        info.update(kernelsu_ramdisk_bytes=ramdisk.stat().st_size,
                    kernelsu_ramdisk_sha256=digest(ramdisk),
                    kernelsu_boot_unpadded_bytes=ksu_unpadded,
                    kernelsu_boot_md5=hashlib.md5(ksu_boot.read_bytes()).hexdigest())
        (dist / TARGET_NOTE_NAME).write_text(target_note(info))
        (dist / ".buildinfo").write_text("".join(f"{k}={v}\n" for k, v in info.items()))
        write_checksums(dist)
        publish(dist, dest)
    print(dest, f"target={target['firmware_target']}", info)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--check":
        try:
            read_package_info(Path(sys.argv[2]))
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            sys.exit(f"Paket tidak valid: {exc}")
    elif len(sys.argv) == 5:
        pack(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    else:
        sys.exit("Pemakaian: pack.py LAB WORK MAX_MIB BOOT_MIB | --check DIST")
