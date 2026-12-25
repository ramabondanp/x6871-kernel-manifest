#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Copy locally audited 7.3 boot images without renaming the M4 originals."""
import argparse
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import tempfile

audit = runpy.run_path(str(Path(__file__).resolve().parents[1] / "audit/verify-m5.py"))
pack, sha, check = audit["pack"], audit["digest"], audit["require"]
LOCAL_CHECKS = {"pinned_sources", "vermagic", "protected_exports", "boot_closure",
                "runtime_closure", "local_abi", "local_imports", "load_lists"}


def copy_image(src, dest, stem, digest):
    # Publish a complete copy without overwriting a simultaneous export.
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        copy = Path(tmp) / src.name
        shutil.copyfile(src, copy)
        check(sha(copy) == digest, "Isi salinan berbeda dari paket")
        for suffix in ("", "-" + digest[:8]):
            path = dest / (stem + suffix + ".img")
            try:
                path.hardlink_to(copy)
            except FileExistsError:
                if path.is_symlink() or not path.is_file() or sha(path) != digest:
                    continue
            return path
    raise ValueError(f"Nama ekspor dan hash pendek bentrok untuk {stem}")


def export_images(dist, report, dest):
    dist, dest = dist.resolve(), dest.resolve()
    check(dest != dist and dist not in dest.parents, "Pisahkan ekspor dari paket M4")
    checks = report.get("checks", {})
    check(checks.keys() == LOCAL_CHECKS and all(v is True for v in checks.values()),
          "Perlu audit lokal 8/8")
    sums = (dist / "SHA256SUMS").read_bytes()
    check(report.get("package_sha256") == hashlib.sha256(sums).hexdigest(),
          "Laporan audit tidak cocok dengan paket")
    info = audit["check_package"](dist)
    hashes = {name: digest for digest, name in
              (row.split("  ", 1) for row in sums.decode().splitlines())}
    version = re.match(r"^(7\.3\.[0-9]+)-", info["kernel_release"])
    check(version, "Versi kernel 7.3 tidak valid")
    stamp = info.get("packed_utc", "")
    images = [(pack["BASE_BOOT_NAME"], stamp, "")]
    if "kernelsu_ramdisk_bytes" in info:
        images.append((pack["KERNELSU_BOOT_NAME"], info.get("kernelsu_packed_utc", stamp), "-ksu"))
    for name, timestamp, variant in images:
        check(re.fullmatch(r"[0-9]{8}-[0-9]{4}", timestamp), "Waktu pengemasan UTC tidak valid")
        # .buildinfo stays in UTC. Only the file name uses WIB (UTC+7).
        timestamp = (datetime.strptime(timestamp, "%Y%m%d-%H%M") +
                     timedelta(hours=7)).strftime("%Y%m%d-%H%M")
        stem = f"boot-{info['device']}-rama982-{version[1]}-{timestamp}{variant}"
        dest.mkdir(parents=True, exist_ok=True)
        path = copy_image(dist / name, dest, stem, hashes[name])
        print(f"{hashes[name]}  {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("work", "audit_dir", "destination"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    export_images(args.work / "M4-experimental",
                  json.loads((args.audit_dir / "report.json").read_text()), args.destination)
