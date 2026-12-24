#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build and unpack a local M4 image. Publish only verified artifacts."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import stat
import struct
import subprocess
import sys
import tempfile

PROFILE = Path(__file__).resolve().parents[2]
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


DEFAULT_KERNELSU_RAMDISK = PROFILE / "ramdisk/kernelsu-ramdisk-7.3.lz4"
BASE_BOOT_NAME = "boot-single-7.3-experimental-rama982.img"
KERNELSU_BOOT_NAME = "boot-single-7.3-experimental-rama982-kernelsu.img"
TARGET_FILE = PROFILE / "firmware.env"
TARGET_NOTE_NAME = "TARGET-FIRMWARE.txt"
TARGET_KEYS = ("device", "product", "model", "firmware_target", "firmware_build",
               "firmware_op", "firmware_incremental")
PARTITIONS = ("system", "vendor", "odm", "product", "system_ext",
              "vendor_dlkm", "odm_dlkm", "system_dlkm")
CONFIG_KEYS = TARGET_KEYS + ("security_patch",) + tuple(f"partition_{x}" for x in PARTITIONS) + (
    "boot_only_version", "boot_only_incremental")


def parse_firmware_build(value):
    match = re.fullmatch(r"([^-]+)-(.+)\(([A-Z0-9]+)\)", value)
    check(match, f"Format build id firmware tidak valid: {value}")
    model, version, op = match.groups()
    target = re.fullmatch(r"([0-9]+)(SP[0-9]+)", version.rsplit(".", 1)[-1])
    check(target, f"Target firmware tidak dikenali pada build id: {value}")
    return dict(model=model, target=target.group(1) + target.group(2), op=op)


def read_config(path=None):
    config = Path(TARGET_FILE if path is None else path)
    check(config.is_file(), f"Profil firmware tidak ditemukan: {config.name}")
    values = dict(row.split("=", 1) for row in config.read_text().splitlines()
                  if row and not row.startswith("#"))
    missing = [key for key in CONFIG_KEYS if not values.get(key)]
    check(not missing, f"Metadata target profil hilang: {', '.join(missing)}")
    target_fields = {key: values[key] for key in CONFIG_KEYS}
    parsed = parse_firmware_build(target_fields["firmware_build"])
    check(parsed["target"] == target_fields["firmware_target"] and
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
    check(not missing, f"Metadata target paket hilang: {', '.join(missing)}")
    for key in ("device", "product", "model"):
        check(info[key] == target[key], f"Perangkat paket salah: {key}={info[key]}")
    for key in ("firmware_target", "firmware_build", "firmware_op", "firmware_incremental"):
        check(info[key] == target[key], f"Target firmware paket berbeda: {key}={info[key]}")
    parsed = parse_firmware_build(info["firmware_build"])
    check(parsed["target"] == info["firmware_target"] and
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


def resolve_kernelsu_ramdisk(path):
    target = DEFAULT_KERNELSU_RAMDISK if path is None else Path(path)
    target = target.resolve()
    check(target.is_file() and target.stat().st_size > 0, f"Ramdisk KernelSU tidak valid: {target}")
    return target


def pack_boot_image(compressed, boot, boot_limit, unpack_dir, ramdisk=None):
    staged = unpack_dir.parent / f"{unpack_dir.name}-stage"
    staged.mkdir()
    img = staged / "boot.img"
    cmd = [TOOLS / "mkbootimg", "--header_version", "4", "--kernel", compressed, "-o", img]
    if ramdisk is not None:
        cmd.extend(["--ramdisk", ramdisk])
    subprocess.run(cmd, check=True)
    unpadded = img.stat().st_size
    check(unpadded < boot_limit * MIB, "boot.img terlalu besar")
    avb = TOOLS / "avbtool"
    subprocess.run([avb, "add_hash_footer", "--image", img, "--partition_name", "boot",
                    "--partition_size", str(boot_limit * MIB), "--hash_algorithm", "sha256"], check=True)
    check(img.stat().st_size == boot_limit * MIB, "Ukuran partisi")
    avb_report = subprocess.check_output([avb, "verify_image", "--image", img], text=True)
    header = subprocess.check_output([TOOLS / "unpack_bootimg", "--boot_img", img,
                                      "--out", unpack_dir], text=True)
    expected_rd = 0 if ramdisk is None else ramdisk.stat().st_size
    check("boot image header version: 4" in header and f"ramdisk size: {expected_rd}" in header, header)
    check(sha(unpack_dir / "kernel") == sha(compressed), "Kernel hasil unpack berbeda")
    if ramdisk is not None:
        check(sha(unpack_dir / "ramdisk") == sha(ramdisk), "Ramdisk hasil unpack berbeda")
    shutil.move(str(img), str(boot))
    return unpadded, avb_report + "\n" + header


def write_checksums(dist):
    sums = "".join(f"{sha(f)}  {f.name}\n" for f in sorted(dist.iterdir()) if f.name != "SHA256SUMS")
    (dist / "SHA256SUMS").write_text(sums)
    subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=dist, check=True)


def verify_checksums(dist):
    files = list(dist.iterdir())
    check(all(p.is_file() and not p.is_symlink() for p in files), "Berkas distribusi M4 tidak valid")
    listed = []
    for row in (dist / "SHA256SUMS").read_text().splitlines():
        match = re.fullmatch(r"[0-9a-f]{64}  ([^/]+)", row)
        check(match, "Format SHA256SUMS tidak valid")
        listed.append(match[1])
    actual = sorted(p.name for p in files if p.name != "SHA256SUMS")
    check(sorted(listed) == actual, "Isi distribusi M4 berbeda dari SHA256SUMS")
    subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=dist, check=True)


def read_package_info(dist, *, require_target=True):
    verify_checksums(dist)
    info = dict(line.split("=", 1) for line in (dist / ".buildinfo").read_text().splitlines())
    record = dist / "relink.json"
    if record.exists() or "build_flow" in info or "m3_evidence_sha256" in info:
        check(info.get("build_flow") == "m3-relink-v1" and record.is_file()
              and info.get("m3_evidence_sha256") == sha(record)
              and json.loads(record.read_text()).get("format") == info["build_flow"],
              "Bukti M3 di paket tidak valid")
    expected = {BASE_BOOT_NAME}
    if any(key.startswith("kernelsu_") for key in info):
        expected.add(KERNELSU_BOOT_NAME)
    images = {p.name for p in dist.glob("*.img")}
    check(images == expected, f"Image boot berbeda dari .buildinfo: {sorted(images ^ expected)}")
    size = int(info.get("boot_bytes", 0))
    for name in expected:
        check(size > 0 and (dist / name).stat().st_size == size, f"Ukuran {name} tidak valid")
    if require_target:
        check_target(info)
        note = dist / TARGET_NOTE_NAME
        check(note.is_file() and note.read_text() == target_note(info),
              "Catatan distribusi target hilang atau berbeda")
    return info


def publish(dist, dest, replace):
    if dest.is_symlink():
        raise ValueError("Symlink pada tujuan M4")
    if not dest.exists():
        dist.rename(dest)
        return
    check(replace and (dest / ".buildinfo").is_file(), "Tujuan sudah ada")
    # Only replace the exact prior distribution. Never discard unrelated files.
    verify_checksums(dest)
    previous = dist.parent / "previous"
    dest.rename(previous)
    try:
        dist.rename(dest)
    except BaseException:
        previous.rename(dest)
        raise


def prepare_lkm(lab, work, tmp, template, info):
    build = runpy.run_path(str(Path(__file__).with_name("kernelsu.py")))["build"]
    ramdisk, metadata = build(lab.resolve(), work.resolve(), tmp.resolve(),
                              template, info["kernel_release"])
    info.update(metadata)
    return ramdisk


def pack(lab, work, raw_limit, boot_limit, kernelsu_ramdisk=None, replace=False):
    if kernelsu_ramdisk is not None:
        kernelsu_ramdisk = resolve_kernelsu_ramdisk(kernelsu_ramdisk)
    target = read_target()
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
    check(replace or not dest.exists(), "Tujuan sudah ada")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        tmp = Path(tmp)
        dist = tmp / "dist"
        dist.mkdir()
        boot = dist / "boot.img"
        unpadded, verify_text = pack_boot_image(compressed, boot, boot_limit, tmp / "unpacked")
        (dist / "verify.txt").write_text(verify_text)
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
                    packed_utc=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M"),
                    **target, kernel_release=report["release"], common=common,
                    kernel_commit=device, vendor_commit=vendor,
                    kernel_dirty_files=0, vendor_dirty_files=0,
                    patch_sha256=sha(m4_series / "loader.patch"),
                    m4_series_sha256=sha(dist / "M4.sha256"),
                    image_bytes=image.stat().st_size, lz4_bytes=compressed.stat().st_size,
                    initramfs_bytes=archive.stat().st_size, boot_unpadded_bytes=unpadded,
                    boot_bytes=boot.stat().st_size, boot_md5=hashlib.md5(boot.read_bytes()).hexdigest())
        if (lab / "single_boot").is_dir():
            record = lab / "gki/m1/relink.json"
            shutil.copyfile(record, dist / record.name)
            info.update(build_flow="m3-relink-v1", m3_evidence_sha256=sha(record))
        boot.rename(dist / BASE_BOOT_NAME)
        if kernelsu_ramdisk is not None:
            kernelsu_ramdisk = prepare_lkm(lab, work, tmp, kernelsu_ramdisk, info)
            ksu_boot = dist / KERNELSU_BOOT_NAME
            ksu_unpadded, ksu_verify = pack_boot_image(
                compressed, ksu_boot, boot_limit, tmp / "unpacked-ksu", ramdisk=kernelsu_ramdisk)
            (dist / "verify-kernelsu.txt").write_text(ksu_verify)
            info.update(kernelsu_ramdisk_bytes=kernelsu_ramdisk.stat().st_size,
                        kernelsu_ramdisk_sha256=sha(kernelsu_ramdisk),
                        kernelsu_boot_unpadded_bytes=ksu_unpadded,
                        kernelsu_boot_md5=hashlib.md5(ksu_boot.read_bytes()).hexdigest())
        (dist / TARGET_NOTE_NAME).write_text(target_note(info))
        (dist / ".buildinfo").write_text("".join(f"{k}={v}\n" for k, v in info.items()))
        write_checksums(dist)
        publish(dist, dest, replace)
    print(dest, f"target={target['firmware_target']}", info)


def repack_kernelsu(dist, boot_limit=64, ramdisk=None, lab=None):
    dist = Path(dist).resolve()
    ramdisk = resolve_kernelsu_ramdisk(ramdisk)
    compressed = dist / "Image.lz4"
    check(compressed.is_file() and (dist / ".buildinfo").is_file(), "Direktori M4 tidak lengkap")
    info = read_package_info(dist)
    check(boot_limit * MIB == int(info["boot_bytes"]), "Ukuran partisi berbeda dari .buildinfo")
    with tempfile.TemporaryDirectory(dir=dist.parent) as tmp:
        tmp = Path(tmp)
        work = dist.parent
        check(sha(compressed) == sha(work / "out/arch/arm64/boot/Image.lz4"),
              "Image kernel berbeda dari work M4")
        ramdisk = prepare_lkm(lab or work.parent / "lab", work, tmp, ramdisk, info)
        ksu_boot = tmp / KERNELSU_BOOT_NAME
        ksu_unpadded, ksu_verify = pack_boot_image(
            compressed, ksu_boot, boot_limit, tmp / "unpacked-ksu", ramdisk=ramdisk)
        ksu_md5 = hashlib.md5(ksu_boot.read_bytes()).hexdigest()
        ksu_sha = sha(ksu_boot)
        staged = shutil.copytree(dist, tmp / "dist")
        ksu_boot.replace(staged / KERNELSU_BOOT_NAME)
        (staged / "verify-kernelsu.txt").write_text(ksu_verify)
        info.update(kernelsu_packed_utc=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M"),
                    kernelsu_ramdisk_bytes=str(ramdisk.stat().st_size),
                    kernelsu_ramdisk_sha256=sha(ramdisk),
                    kernelsu_boot_unpadded_bytes=str(ksu_unpadded),
                    kernelsu_boot_md5=ksu_md5)
        (staged / TARGET_NOTE_NAME).write_text(target_note(info))
        (staged / ".buildinfo").write_text("".join(f"{k}={v}\n" for k, v in info.items()))
        write_checksums(staged)
        read_package_info(staged)
        publish(staged, dist, True)
    print(dist / KERNELSU_BOOT_NAME, dict(sha256=ksu_sha, md5=ksu_md5,
                                          ramdisk_bytes=info["kernelsu_ramdisk_bytes"],
                                          ramdisk_sha256=info["kernelsu_ramdisk_sha256"]))


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "--repack-kernelsu":
        dist = Path(args[1])
        boot_limit = 64
        ramdisk = None
        lab = None
        i = 2
        while i < len(args):
            if args[i] == "--lab":
                lab = Path(args[i + 1])
                i += 2
            elif args[i] == "--boot-size-mib":
                boot_limit = int(args[i + 1])
                i += 2
            elif args[i] in ("--kernelsu-ramdisk", "--ksu-ramdisk"):
                ramdisk = Path(args[i + 1])
                i += 2
            else:
                raise SystemExit(f"Opsi tidak dikenal: {args[i]}")
        repack_kernelsu(dist, boot_limit=boot_limit, ramdisk=ramdisk, lab=lab)
        return
    check(len(args) >= 4, "Pemakaian: pack.py LAB WORK MAX_MIB BOOT_MIB [--with-kernelsu | --kernelsu-ramdisk PATH]")
    lab, work, raw_limit, boot_limit = Path(args[0]), Path(args[1]), int(args[2]), int(args[3])
    ramdisk = None
    replace = False
    i = 4
    while i < len(args):
        if args[i] == "--incremental":
            check((work / ".m4-inputs").is_file(), "Cache M4 belum divalidasi")
            replace = True
            i += 1
        elif args[i] in ("--with-kernelsu", "--with-ksu"):
            ramdisk = DEFAULT_KERNELSU_RAMDISK
            i += 1
        elif args[i] in ("--kernelsu-ramdisk", "--ksu-ramdisk"):
            check(i + 1 < len(args), "Berikan path ramdisk KernelSU")
            ramdisk = Path(args[i + 1])
            i += 2
        else:
            raise SystemExit(f"Opsi tidak dikenal: {args[i]}")
    pack(lab, work, raw_limit, boot_limit, kernelsu_ramdisk=ramdisk, replace=replace)


if __name__ == "__main__":
    main()
