#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Stage generated DDK rules and check the X6871 object inventory before modpost."""

import argparse
import ast
from pathlib import Path
import re
import runpy

PROFILE = Path(__file__).resolve().parents[2]
MANIFEST = PROFILE.parents[1]
read_list = runpy.run_path(str(MANIFEST / "tools/module_list.py"))["read_module_list"]
REMOVED = {"hiber", "trans_sched", "task_turbo", "vip_engine", "mtk-vcodec-sys-api", "irq_monitor"}
RESTORED = REMOVED - {"irq_monitor"}
CONFIGURED = {"gps_drv_dl_v050", "mali_kbase_mt6895_a16w", "mali_mgm_mt6895_a16w",
              "mali_prot_alloc_mt6895_a16w"}
CORE = {"scheduler", "mtk_core_ctl", "cpufreq_sugov_ext", "mtk_game", "videogo",
        "mtk-vcodec-enc", "mtk-vcodec-dec", "ufs-mediatek-mod", "mediatek_drm_v1"}


def write(path, data):
    # Kbuild tracks the response files as prerequisites. Keep unchanged mtimes.
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError(f"Symlink output tidak diizinkan {path}")
    if not path.exists() or path.read_text() != data:
        path.write_text(data)


def targets(labels, full=False):
    rules = {}
    configs = set()
    for label in labels:
        match = re.fullmatch(
            r"//((?:kernel_device_modules-7\.3|vendor/mediatek/kernel_modules)/[\w./+-]+):"
            r"([\w.+-]+)\.mgk_64_k73\.7\.3\.user_(makefiles|config)", label)
        if not match or ".." in Path(match[1]).parts:
            raise ValueError(f"Label di luar profil {label}")
        package, name, kind = match.groups()
        if name in (REMOVED - RESTORED if full else REMOVED) or name in (".", ".."):
            raise ValueError(f"Dependensi di luar profil {name}")
        key = package, name
        if kind == "config":
            configs.add(key)
        else:
            rules[key] = label.split(":")[1]
    if not rules or configs - rules.keys():
        raise ValueError("Daftar target DDK tidak lengkap")
    if CONFIGURED - {name for _, name in configs}:
        raise ValueError("Konfigurasi Mali atau GPS tidak lengkap")
    if (CORE | (RESTORED if full else set())) - {name for _, name in rules}:
        raise ValueError("Target inti X6871 tidak lengkap")
    return rules, configs


def stage(ws, root, full=False):
    rules, configs = targets((root / "targets").read_text().splitlines(), full)
    mgk = root.parent / "mgk/ws"
    base = (mgk / "bazel-bin").resolve(strict=True)
    execution = (mgk / "bazel-ws").resolve(strict=True)
    if not base.is_relative_to(execution) or not execution.is_relative_to(mgk.parent / "out"):
        raise ValueError("Output Bazel bukan milik profil 7.3")
    names = set()
    entries = []
    for (package, name), rule in sorted(rules.items()):
        # Distinct packages can use the same target name.
        alias = name if name not in names else name + "_" + Path(package).name
        if alias in names:
            raise ValueError(f"Nama target ganda {alias}")
        names.add(alias)
        entries.append(f"obj-m += {alias}/\n")
        link = root / "src" / alias
        link.parent.mkdir(exist_ok=True)
        if not link.is_symlink():
            link.symlink_to(ws / package)
        if link.resolve(strict=True) != (ws / package).resolve(strict=True):
            raise ValueError(f"Direktori sumber berbeda {link}")
        source = base / package / rule / "makefiles"
        if not (source / "Kbuild").is_file():
            raise ValueError(f"Kbuild tidak ditemukan untuk {rule}")
        obj = root / "obj" / alias
        prefix = ""
        if (package, name) in configs:
            cfg = rule.removesuffix("_makefiles") + "_config"
            inc = base / package / cfg / "out_dir/include"
            if not (inc / "generated/autoconf.h").is_file():
                raise ValueError(f"Konfigurasi DDK tidak ditemukan untuk {name}")
            prefix = (f"include {inc}/config/auto.conf\n"
                      f"LINUXINCLUDE := -I{inc} $(LINUXINCLUDE)\n")
        for path in source.rglob("*"):
            if not path.is_file():
                continue
            sub = path.relative_to(source)
            if path.name == "Kbuild":
                write(root / "rules" / alias / sub, prefix + path.read_text())
            elif path.name == "ddk_modinfo.c":
                write(obj / sub, path.read_text())
            elif path.name.endswith("_shipped"):
                flags = path.read_text().replace("$(ROOT_DIR)", str(execution))
                flags = flags.replace("$(COMMON_OUT_DIR)/" + package, str(obj))
                write(obj / sub.as_posix().removesuffix("_shipped"), flags)
    write(root / "rules/Kbuild", "".join(entries))
    print(f"{len(rules)} target DDK, {len(configs)} konfigurasi modul")


def inventory(obj, full=False):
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
        if path.stem in (REMOVED - RESTORED if full else REMOVED) or path.stem in names:
            raise ValueError(f"Objek di luar profil atau ganda {item}")
        names.add(path.stem)
    required = CORE | (RESTORED if full else set())
    if required - names:
        raise ValueError(f"Objek inti tidak lengkap {sorted(required - names)}")
    return {name + ".ko" for name in names}


def mgk_modules(ws):
    mgk = ws / "kernel_device_modules-7.3/kernel/kleaf/mgk_modules.bzl"
    declared = next(ast.literal_eval(n.value) for n in ast.parse(mgk.read_text()).body
                    if isinstance(n, ast.Assign) and n.targets[0].id == "_MGK_MODULE_EXT_OUTS")
    return {Path(p).name for p in declared}


def verify(ws, root, full=False):
    oot = inventory(root / "obj", full)
    gki = {Path(p).name for p in read_list((ws / "gki/m1/modules-production.txt" if full else root.parent / "m1/modules-production.txt"))}
    device = MANIFEST / "devices/x6871"
    requested = set()
    for name in ("modules.load", "stage2-modules.txt", "ondemand-modules.txt"):
        requested.update(read_list(device / name))
    for partition in ("vendor_dlkm", "odm_dlkm"):
        folder = PROFILE / "devices/x6871/dlkm" / partition
        if full:
            folder = folder / "full"
        staged = set(read_list(folder / "modules.txt"))
        if set(read_list(folder / "modules.load")) - staged or staged & gki:
            raise ValueError(f"Daftar muat atau staging keliru pada {partition}")
        requested.update(staged)
    # MGK also builds in-tree modules from common with the device .config.
    declared = mgk_modules(ws)
    pending = requested - oot - gki
    missing = pending - declared
    if missing:
        raise ValueError(f"Modul tanpa penyedia {sorted(missing)}")
    if full:
        # DDK builds several mutually exclusive platforms. Pass only the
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
    print("Modul dari in-tree MGK — " + ", ".join(sorted(pending)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["stage", "verify"])
    parser.add_argument("--ws", type=Path, required=True)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    ws = args.ws.resolve()
    try:
        {"stage": stage, "verify": verify}[args.action](ws, (ws / "out_bazel_7.3/m2").resolve(), args.full)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Gagal memeriksa M2 — {exc}\n")
