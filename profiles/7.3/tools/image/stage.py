#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Select the audited modules and pack them into the initramfs."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS), str(TOOLS.parents[2] / "tools")]
from image import initramfs
from image.cache import reuse_image
from module_list import read_module_list

PROFILE = TOOLS.parent
ROOT = PROFILE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def select(lab, work):
    built = lab / "modules"
    gki = lab / "gki"
    audit = json.loads((built / "abi.json").read_text())
    if audit["errors"] or not audit["modules"]["oot"]:
        raise ValueError("Audit modul gagal")
    inventory = {name: digest for digest, name in
                 (line.split() for line in (built / "modules.sha256").read_text().splitlines())}
    if len(inventory) != sum(audit["modules"].values()):
        raise ValueError("Inventaris modul tidak lengkap")
    production = read_module_list(lab / "evidence/modules-production.txt")
    system = work / "system"
    local = work / "staging" / audit["release"]
    system.mkdir()
    local.mkdir(parents=True)
    for name in production:
        src = gki / name
        if sha(src) != inventory.pop(name):
            raise ValueError(name)
        (system / name).symlink_to(src.resolve())
    for folder in (built / "device", lab / "mgk"):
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


def stage(lab, work, inputs):
    local = select(lab, inputs)
    if (work / "stage").is_symlink():
        raise ValueError("Symlink pada direktori staging")
    archive = inputs / "new.cpio"
    initramfs.main([str(arg) for arg in (
        "--staging", local, "--system-dlkm-dir", inputs / "system",
        "--system-dlkm-load", lab / "gki/system_dlkm.modules.load",
        "--trigger-ko", work / "trigger/single_boot_dlkm.ko",
        "--system-map", work / "out/System.map",
        "--vmlinux-symvers", work / "out/vmlinux.symvers",
        "--common-dir", lab / "common", "--device-dir", inputs / "device",
        "--kbuild-dir", work / "out", "--work-dir", work / "stage",
        "--out-cpio", archive, "--module-cache", work / "module-cache",
    )])
    if reuse_image(work, archive):
        print("[image] initramfs identik, pakai ulang Image.lz4")
        return
    archive.replace(work / "initramfs.cpio.new")


if __name__ == "__main__":
    lab, work = (Path(x).resolve() for x in sys.argv[1:])
    with tempfile.TemporaryDirectory(dir=work) as scratch:
        stage(lab, work, Path(scratch))
