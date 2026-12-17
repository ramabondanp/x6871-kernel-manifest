#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Select only modules from the audited M3.6 inventory for M4."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PROFILE = Path(__file__).resolve().parents[1]
ROOT = PROFILE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from module_list import read_module_list


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def select(lab, work):
    m2 = lab / "out_bazel_7.3/m2"
    gki = lab / "bazel-bin/common/kernel_aarch64"
    audit = json.loads((m2 / "abi.json").read_text())
    if audit["errors"] or not audit["modules"]["oot"]:
        raise ValueError("Audit M3.5 gagal")
    inventory = {name: digest for digest, name in
                 (line.split() for line in (m2 / "modules.sha256").read_text().splitlines())}
    if len(inventory) != sum(audit["modules"].values()):
        raise ValueError("Inventaris modul tidak lengkap")
    production = read_module_list(lab / "gki/m1/modules-production.txt")
    system = work / "system"
    local = work / "staging" / audit["release"]
    system.mkdir()
    local.mkdir(parents=True)
    for name in production:
        src = gki / name
        if sha(src) != inventory.pop(name):
            raise ValueError(name)
        (system / name).symlink_to(src.resolve())
    for folder in (m2 / "device", m2.parent / "in-tree/common"):
        for row in (folder / "modules.order").read_text().splitlines():
            src = folder / Path(row).with_suffix(".ko")
            if src.name in inventory and sha(src) == inventory[src.name]:
                (local / src.name).symlink_to(src.resolve())
                del inventory[src.name]
    if inventory:
        raise ValueError(f"Modul hilang atau SHA berbeda {sorted(inventory)}")

    # Flatten @include before passing lists to the shared staging utility.
    device = work / "device"
    device.mkdir()
    for filename in ("modules.load", "modules.load.recovery", "recovery-modules.txt",
                     "stage2-modules.txt", "ondemand-modules.txt"):
        names = read_module_list(ROOT / "devices/x6871" / filename)
        if filename == "recovery-modules.txt":
            # Include MGK providers for depmod. Unreachable modules are pruned.
            names = sorted(set(names) | {f.name for f in local.glob("*.ko")})
        (device / filename).write_text("".join(name + "\n" for name in names))
    for part in ("vendor_dlkm", "odm_dlkm"):
        dest = device / "dlkm" / part
        dest.mkdir(parents=True)
        for filename in ("modules.txt", "modules.load"):
            names = read_module_list(PROFILE / "devices/x6871/dlkm" / part / "full" / filename)
            (dest / filename).write_text("".join(name + "\n" for name in names))
    return local


def stage(lab, work, inputs, incremental):
    local = select(lab, inputs)
    options = ["--module-cache", work / "module-cache"] if incremental else []
    if (work / "stage").is_symlink():
        raise ValueError("Symlink pada direktori staging M4")
    archive = inputs / "new.cpio"
    subprocess.run([
        sys.executable, "-B", ROOT / "tools/single-boot/stage-single-boot.py",
        "--staging", local, "--system-dlkm-dir", inputs / "system",
        "--system-dlkm-load", lab / "bazel-bin/common/kernel_aarch64_system_dlkm_image/system_dlkm.modules.load",
        "--trigger-ko", work / "trigger/single_boot_dlkm.ko",
        "--system-map", work / "out/System.map",
        "--vmlinux-symvers", work / "out/vmlinux.symvers",
        "--common-dir", work / "common", "--manifest-root", ROOT, "--device-dir", inputs / "device",
        "--kbuild-dir", work / "out", "--work-dir", work / "stage",
        "--out-cpio", archive, *options,
    ], check=True)
    if incremental:
        from m4cache import reuse_image
        if reuse_image(work):
            print("[M4] initramfs identik, gunakan Image.lz4 terverifikasi")
            return
    archive.replace(work / "initramfs.cpio.new")


if __name__ == "__main__":
    lab, work = (Path(x).resolve() for x in sys.argv[1:3])
    with tempfile.TemporaryDirectory(dir=work) as scratch:
        stage(lab, work, Path(scratch), sys.argv[3:] == ["--incremental"])
