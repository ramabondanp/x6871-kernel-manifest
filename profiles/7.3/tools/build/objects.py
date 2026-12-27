#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the external objects and select the modules that X6871 loads."""

import argparse
import ast
from pathlib import Path
import re
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS), str(TOOLS.parents[2] / "tools")]
from build.module_rules import write
from helpers import PROFILE
from module_list import read_module_list

MANIFEST = TOOLS.parents[2]
CORE = {"scheduler", "mtk_core_ctl", "cpufreq_sugov_ext", "mtk_game", "videogo",
        "mtk-vcodec-enc", "mtk-vcodec-dec", "ufs-mediatek-mod", "mediatek_drm_v1", "hiber",
        "trans_sched", "task_turbo", "vip_engine", "mtk-vcodec-sys-api"}


def inventory(obj):
    paths = (obj / "modules.order").read_text().splitlines()
    names = set()
    for item in paths:
        path = obj / item
        if path.suffix != ".o" or not path.resolve().is_relative_to(obj):
            raise ValueError(f"Jalur objek tidak valid {item}")
        with path.open("rb") as stream:
            header = stream.read(20)
        # ELF64 little-endian, ET_REL, EM_AARCH64.
        if header[:6] != b"\x7fELF\x02\x01" or header[16:20] != b"\x01\x00\xb7\x00":
            raise ValueError(f"Objek bukan AArch64 {item}")
        if path.stem == "irq_monitor" or path.stem in names:
            raise ValueError(f"Objek di luar profil atau ganda {item}")
        names.add(path.stem)
    if CORE - names:
        raise ValueError(f"Objek inti tidak lengkap {sorted(CORE - names)}")
    return {name + ".ko" for name in names}


def mgk_modules(ws):
    mgk = ws / "kernel_device_modules-7.3/kernel/kleaf/mgk_modules.bzl"
    declared = next(ast.literal_eval(n.value) for n in ast.parse(mgk.read_text()).body
                    if isinstance(n, ast.Assign) and n.targets[0].id == "_MGK_MODULE_EXT_OUTS")
    return {Path(p).name for p in declared}


def verify(lab):
    root = lab / "modules"
    oot = inventory(root / "obj")
    gki = {Path(p).name for p in read_module_list(lab / "evidence/modules-production.txt")}
    device = MANIFEST / "devices/x6871"
    requested = set()
    for name in ("modules.load", "stage2-modules.txt", "ondemand-modules.txt"):
        requested.update(read_module_list(device / name))
    for partition in ("vendor_dlkm", "odm_dlkm"):
        folder = PROFILE / "devices/x6871/dlkm" / partition / "full"
        staged = set(read_module_list(folder / "modules.txt"))
        if set(read_module_list(folder / "modules.load")) - staged or staged & gki:
            raise ValueError(f"Daftar muat atau staging keliru pada {partition}")
        requested.update(staged)
    # MGK also builds in-tree modules from common with the device .config.
    declared = mgk_modules(lab)
    pending = requested - oot - gki
    missing = pending - declared
    if missing:
        raise ValueError(f"Modul tanpa penyedia {sorted(missing)}")
    # Some targets are for other platforms or replace each other. Pass only the
    # device-selected objects to a second, independent modpost.
    runtime = root / "device"
    runtime.mkdir(exist_ok=True)
    parts = runtime / "parts"
    if not parts.is_symlink():
        parts.symlink_to(root / "obj")
    if parts.resolve(strict=True) != root / "obj":
        raise ValueError("Sumber objek runtime berbeda")
    selected = []
    for line in (root / "obj/modules.order").read_text().splitlines():
        source = root / "obj" / line
        if source.with_suffix(".ko").name not in requested:
            continue
        # Keep every original compilation unit and its .o.cmd CRCs.
        units = source.with_suffix(".mod").read_text().splitlines()
        if not units or any(not re.fullmatch(r"[\w./+-]+[.]o", u) or ".." in u
                            or u.startswith("/") for u in units):
            raise ValueError(f"Daftar komponen tidak valid {source}")
        inputs = " ".join("parts/" + u for u in units)
        selected.append(f"obj-m += {source.name}\n{source.stem}-y := {inputs}\n")
    if len(selected) != len(oot & requested):
        raise ValueError("Jumlah objek runtime berbeda")
    write(runtime / "Kbuild", "".join(selected))
    write(root / "runtime.txt", "".join(n + "\n" for n in sorted(oot & requested)))
    write(root / "objects.txt", "".join(name + "\n" for name in sorted(oot)))
    print(f"{len(oot)} objek OOT AArch64, {len(requested)} nama unik dalam daftar X6871")
    print("Modul MTK dari common: " + ", ".join(sorted(pending)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    args = parser.parse_args()
    try:
        verify(args.lab.resolve())
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Gagal memeriksa objek modul: {exc}\n")
