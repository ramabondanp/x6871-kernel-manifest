# SPDX-License-Identifier: GPL-2.0-only
"""Read module versions, load lists and GKI exports for the profile verifiers."""

import os
from pathlib import Path
import re
import struct
import subprocess


def dump_section(path: str, sec: str) -> bytes:
    p = subprocess.run(
        ["llvm-objcopy", f"--dump-section={sec}=/dev/stdout", path, "/dev/null"],
        capture_output=True,
    )
    return p.stdout if p.returncode == 0 else b""


def parse_ko(path: str):
    secs_out = subprocess.check_output(["readelf", "-SW", path], text=True)
    sec_idx_name = {}
    for line in secs_out.splitlines():
        s = line.strip()
        if s.startswith("["):
            try:
                idx = int(s[1 : s.index("]")].strip())
                sec_idx_name[str(idx)] = s[s.index("]") + 1 :].split()[0]
            except Exception:
                pass
    sec_data = {
        s: dump_section(path, s)
        for s in ("__kcrctab", "__kcrctab_gpl")
        if s in sec_idx_name.values()
    }
    sym_out = subprocess.check_output(["readelf", "-sW", path], text=True)
    exports = {}
    weak_imports = set()
    for line in sym_out.splitlines():
        cols = line.split()
        if len(cols) < 8:
            continue
        val, bind, ndx, name = cols[1], cols[4], cols[6], cols[7]
        if ndx == "UND" and bind == "WEAK":
            weak_imports.add(name)
        elif name.startswith("__crc_"):
            sym = name[6:]
            if ndx == "ABS":
                exports[sym] = int(val, 16)
            elif ndx in sec_idx_name and sec_idx_name[ndx] in sec_data:
                off = int(val, 16)
                exports[sym] = struct.unpack("<I", sec_data[sec_idx_name[ndx]][off : off + 4])[0]

    sec_ver = dump_section(path, "__versions")
    imp_crcs = {}
    for i in range(0, len(sec_ver), 64):
        chunk = sec_ver[i : i + 64]
        if len(chunk) < 64:
            break
        crc = struct.unpack("<Q", chunk[:8])[0]
        name = chunk[8:].split(b"\x00", 1)[0].decode("ascii", errors="ignore")
        if name:
            imp_crcs[name] = crc

    # The legacy table omits names that do not fit in a modversion_info.
    # Read the extended table too, and reject inconsistent CRCs if both exist.
    ext_sections = {"__version_ext_names", "__version_ext_crcs"}
    present_ext_sections = ext_sections & set(sec_idx_name.values())
    if present_ext_sections:
        if present_ext_sections != ext_sections:
            raise ValueError(f"{path}: incomplete extended modversion table")
        names = dump_section(path, "__version_ext_names")
        crcs = dump_section(path, "__version_ext_crcs")
        if names and not names.endswith(b"\x00"):
            raise ValueError(f"{path}: unterminated extended modversion name")
        # The compiler may append a second NUL after the last name.
        payload = names.rstrip(b"\x00")
        entries = payload.split(b"\x00") if payload else []
        if len(crcs) != 4 * len(entries) or any(not name for name in entries):
            raise ValueError(f"{path}: invalid extended modversion table")
        for raw_name, (crc,) in zip(entries, struct.iter_unpack("<I", crcs)):
            name = raw_name.decode("ascii")
            if name in imp_crcs and imp_crcs[name] != crc:
                raise ValueError(f"{path}: conflicting modversion CRCs for {name}")
            imp_crcs[name] = crc

    vermagic = subprocess.check_output(["modinfo", "-F", "vermagic", path], text=True).strip()
    return exports, weak_imports, imp_crcs, vermagic


def load_abi_stg(abi_path: str):
    abi_crcs = {}
    in_sym = False
    name = None
    crc = None
    with open(abi_path) as f:
        for line in f:
            s = line.strip()
            if s == "elf_symbol {":
                in_sym = True
                name = None
                crc = None
            elif in_sym:
                if s.startswith('name: "'):
                    name = s[7:-1]
                elif s.startswith("crc: "):
                    crc = int(s[5:], 0)
                elif s == "}":
                    if name and crc is not None:
                        abi_crcs[name] = crc
                    in_sym = False
    return abi_crcs


def load_unprotected_gki_mods(modules_bzl_path: str):
    txt = open(modules_bzl_path).read()
    m = re.search(r"_COMMON_UNPROTECTED_MODULES_LIST\s*=\s*\[([^\]]*)\]", txt, re.S)
    if not m:
        return {"drivers/block/zram/zram", "mm/zsmalloc"}
    mods = set()
    for p in re.findall(r'"([^"]+\.ko)"', m.group(1)):
        mods.add(p[:-3])
    return mods


def load_protected_gki_basenames(modules_bzl_path: str, unprotected: set):
    txt = open(modules_bzl_path).read()
    all_ko = {os.path.basename(p) for p in re.findall(r'"([^"]+\.ko)"', txt)}
    unprot_ko = {os.path.basename(p) + ".ko" for p in unprotected}
    return all_ko - unprot_ko


def check_load_and_dep(mod_dir: str, errors: list):
    """Check the load lists and modules.dep of the packed Single Boot modules."""
    part = "single_boot"
    kos = {f for f in os.listdir(mod_dir) if f.endswith(".ko")}
    if not kos:
        errors.append(f"{part}: no .ko files in {mod_dir}")
    for load_name in ("modules.load", "modules.load.recovery", "single_boot_batch.load",
                      "single_boot_post_vendor.load"):
        lp = os.path.join(mod_dir, load_name)
        if not os.path.isfile(lp):
            errors.append(f"{part}: missing {load_name}")
            continue
        entries = []
        for line in Path(lp).read_text().splitlines():
            entry = line.strip()
            if not entry or entry.startswith("#"):
                continue
            bn = os.path.basename(entry)
            entries.append(bn)
            if bn not in kos:
                errors.append(f"{part}/{load_name}: dangling entry {entry}")
        if not entries:
            errors.append(f"{part}/{load_name}: no modules to load")
        if load_name == "modules.load" and (not entries or entries[-1] != "single_boot_dlkm.ko"):
            errors.append("single_boot/modules.load: must end with single_boot_dlkm.ko")
        if load_name == "modules.load.recovery" and "single_boot_dlkm.ko" in entries:
            errors.append("single_boot/modules.load.recovery: must not contain single_boot_dlkm.ko")

    dep_path = os.path.join(mod_dir, "modules.dep")
    if not os.path.isfile(dep_path):
        errors.append(f"{part}: missing modules.dep")
    else:
        dep_lines = Path(dep_path).read_text().splitlines()
        dep_modules = {os.path.basename(l.split(":", 1)[0].strip()) for l in dep_lines if ":" in l}
        missing = sorted(kos - dep_modules)
        if missing:
            errors.append(f"{part}/modules.dep: missing entries for {len(missing)} modules: {', '.join(missing[:5])}")
        usb_dp = [l for l in dep_lines if l.startswith("/lib/modules/usb_dp_selector.ko:")]
        if usb_dp and "/lib/modules/mediatek_drm_v1.ko" not in usb_dp[0]:
            errors.append(f"{part}/modules.dep: usb_dp_selector.ko missing mediatek_drm_v1.ko dep")
        for line in dep_lines:
            if ":" not in line:
                continue
            lhs, rhs = line.split(":", 1)
            for item in [lhs.strip()] + rhs.split():
                bn = os.path.basename(item)
                if bn and bn not in kos:
                    errors.append(f"{part}/modules.dep: references missing module {item}")
