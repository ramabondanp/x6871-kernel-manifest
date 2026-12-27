#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Copy locally audited boot images under their public names."""
import argparse
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from helpers import digest, require, setting
from image import pack
from verify.abi import check_package

LOCAL_CHECKS = {"pinned_sources", "vermagic", "protected_exports", "boot_closure",
                "runtime_closure", "local_abi", "local_imports", "load_lists"}


def copy_image(src, dest, stem, expected):
    # Publish a complete copy without overwriting a simultaneous export.
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        copy = Path(tmp) / src.name
        shutil.copyfile(src, copy)
        require(digest(copy) == expected, "Isi salinan berbeda dari paket")
        for suffix in ("", "-" + expected[:8]):
            path = dest / (stem + suffix + ".img")
            try:
                path.hardlink_to(copy)
            except FileExistsError:
                if path.is_symlink() or not path.is_file() or digest(path) != expected:
                    continue
            return path
    raise ValueError(f"Nama ekspor dan hash pendek bentrok untuk {stem}")


def audited_package(dist, report):
    checks = report.get("checks", {})
    require(checks.keys() == LOCAL_CHECKS and all(v is True for v in checks.values()),
          "Perlu audit lokal 8/8")
    sums = (dist / "SHA256SUMS").read_bytes()
    require(report.get("package_sha256") == hashlib.sha256(sums).hexdigest(),
          "Laporan audit tidak cocok dengan paket")
    info = check_package(dist)
    hashes = {name: value for value, name in
              (row.split("  ", 1) for row in sums.decode().splitlines())}
    return info, hashes


def export_images(dist, report, dest):
    dist, dest = dist.resolve(), dest.resolve()
    require(dest != dist and dist not in dest.parents, "Pisahkan ekspor dari paket")
    info, hashes = audited_package(dist, report)
    series = setting("LINUX_SERIES")
    version = re.match(rf"^({re.escape(series)}\.[0-9]+)-", info["kernel_release"])
    require(version, f"Versi kernel {series} tidak valid")
    stamp = info.get("packed_utc", "")
    require(re.fullmatch(r"[0-9]{8}-[0-9]{4}", stamp), "Waktu pengemasan UTC tidak valid")
    # .buildinfo stays in UTC. Only the file name uses WIB (UTC+7).
    stamp = (datetime.strptime(stamp, "%Y%m%d-%H%M") + timedelta(hours=7)).strftime("%Y%m%d-%H%M")
    images = [(pack.BASE_BOOT_NAME, "")]
    if "kernelsu_ramdisk_bytes" in info:
        images.append((pack.KERNELSU_BOOT_NAME, "-ksu"))
    for name, variant in images:
        stem = f"boot-{info['device']}-rama982-{version[1]}-{stamp}{variant}"
        dest.mkdir(parents=True, exist_ok=True)
        path = copy_image(dist / name, dest, stem, hashes[name])
        print(f"{hashes[name]}  {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("work", "audit_dir", "destination"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    export_images(args.work / "dist",
                  json.loads((args.audit_dir / "report.json").read_text()), args.destination)
