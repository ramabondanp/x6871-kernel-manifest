#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Bandingkan perintah dan layout arm64 pada header X6871, tanpa menjalankan driver."""
import argparse
import difflib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify.toolchain import clang_tool


def probe(ws, version, clang, tmp):
    device = ws / f"kernel_device_modules-{version}/drivers/misc"
    video = (device / "mediatek/videogo/videogo_driver.h").read_text()
    hiber = (device / "hiber/tran_hiber.h").read_text()
    binder = ws / "common/include/uapi/linux/android/binder.h"
    mali = (ws / "vendor/mediatek/kernel_modules/gpu/gpu_mali/mali_avalon/a16w"
            / "drivers/gpu/arm/midgard/include/uapi/gpu/arm/midgard/mali_kbase_ioctl.h")
    # Profil UAPI tanpa opsi pengujian Mali atau kebijakan SLC opsional.
    snippets = ["#define IS_ENABLED(x) 0", f'#include "{binder}"', f'#include "{mali}"']
    for text, pattern in ((hiber, r"^#define INTERFACETOKEN_BUFF_SIZE .*"),
                          (video, r"^#define VGO_IOCTL_.*"),
                          (video, r"^enum vgo_powerhal_type \{[^}]+\};"),
                          (video, r"^struct (?:inst_data_user|vgo_powerhal_info) \{[^}]+\};"),
                          (hiber, r"^struct hiber_message \{[^}]+\};")):
        matches = re.findall(pattern, text, re.M)
        if not matches:
            raise ValueError(f"Deklarasi hilang {pattern}")
        snippets.extend(matches)
    source = "\n".join(snippets) + "\n"
    args = [clang, "--target=aarch64-linux-gnu", "-I", tmp, "-I/usr/include", "-x", "c", "-"]
    pre = subprocess.check_output(args + ["-E", "-dD"], input=source, text=True)
    macros = re.findall(r"^#define ((?:KBASE_IOCTL_|VGO_IOCTL_)\w+)\s+_IO", pre, re.M)
    commands = re.findall(r"^\s*((?:BINDER_|BC_|BR_)\w+)\s*=\s*_IO", binder.read_text(), re.M)
    names = sorted(set(macros + commands))
    source += "".join(f"const unsigned val_{name} = {name};\n" for name in names)
    ir = tmp / "commands.ll"
    dump = subprocess.check_output(args + ["-S", "-emit-llvm", "-o", ir, "-Xclang",
                                          "-fdump-record-layouts-complete"], input=source, text=True)
    values = {name: f"0x{int(value) & 0xffffffff:08x}" for name, value in
              re.findall(r"@val_(\w+) = .*constant i32 (-?\d+)", ir.read_text())}
    layout = dump.split("*** Dumping IRgen")[0]
    layout = re.sub(r"\((anonymous|unnamed) at [^)]*\)", "(anonymous)", layout)
    if len(values) != len(names) or len(names) < 119 or "struct hiber_message" not in layout:
        raise ValueError("Hasil kompilasi UAPI tidak lengkap")
    flags = dict(re.findall(r"^\s*(TF_\w+)\s*=\s*(\w+)", binder.read_text(), re.M))
    return values, layout.splitlines(keepends=True), flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stable", type=Path, help="Root workspace 6.18")
    parser.add_argument("--full", type=Path, help="Periksa sumber full dan wajibkan flag Binder cocok")
    args = parser.parse_args()
    ws = Path.cwd()
    clang = clang_tool(ws, "clang")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        (tmp / "asm").symlink_to("/usr/include/asm-generic")
        old, before, flags = probe(args.stable.resolve(), "6.18", clang, tmp)
        new, after, current = probe(args.full.resolve() if args.full else ws, "7.3", clang, tmp)
    print(json.dumps(dict(commands=new, layouts=after.count("*** Dumping AST Record Layout\n"),
                          flags_removed=sorted(flags.items() - current.items()),
                          flags_added=sorted(current.items() - flags.items())), indent=2))
    if old != new or before != after:
        print("".join(difflib.unified_diff(before, after, "6.18", "7.3")))
        for name in sorted(old.keys() | new.keys()):
            if old.get(name) != new.get(name):
                print(name, old.get(name), new.get(name))
        raise SystemExit("Kode perintah atau layout berubah")
    if args.full and (flags != current or current.get("TF_DEFER_COMPLETE") != "0x80"):
        raise SystemExit("Flag transaksi Binder berbeda atau tidak lengkap")


if __name__ == "__main__":
    main()
