#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Cocokkan pemilihan sensor LVTS MT6895 pada port dengan tabel modul stock."""
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

from elftools.elf.elffile import ELFFile

ENTRY = 100  # sizeof(struct tc_settings) pada modul stock
FUNCS = ("lvts_get_tssel", "init_controller_v4", "mt6895_device_read_count_rc_n")


def extract(source, pattern):
    match = re.search(pattern, source, re.M | re.S)
    if not match:
        raise ValueError(pattern)
    return match[0]


def generate(device):
    thermal = device / "drivers/thermal/mediatek"
    header = (thermal / "soc_temp_lvts.h").read_text()
    driver = (thermal / "soc_temp_lvts.c").read_text()
    defs = [re.sub(r"^#include.*$", "", header, flags=re.M)]
    defs += re.findall(r"^#define (?:SET|SELECT|KICK)_\w+(?:_V4|_6895)\b(?:.*\\\n)*.*$",
                       driver, re.M)
    defs += [extract(driver, rf"^enum mt6895_lvts_{name} \{{.*?^\}};")
             for name in ("domain", "sensor_enum", "controller_enum")]
    funcs = [extract(driver, rf"^static (?:unsigned )?\w+ {name}\([^;{{]*\)\n\{{.*?^\}}")
             for name in FUNCS if f" {name}(" in driver]
    funcs.append(extract(driver, r"^static struct tc_settings mt6895_tc_settings\[\].*?^\};"))
    return "\n".join(defs), "\n".join(funcs)


def stock_table(module):
    """Hasilkan (jumlah titik, sensor, masukan) tiap kontroler dari modul stock."""
    with module.open("rb") as f:
        elf = ELFFile(f)
        sym = elf.get_section_by_name(".symtab").get_symbol_by_name("mt6895_tc_settings")[0]
        start = sym["st_value"]
        data = elf.get_section(sym["st_shndx"]).data()[start:start + sym["st_size"]]
    if len(data) != 8 * ENTRY:
        raise ValueError("Ukuran mt6895_tc_settings stock berubah")
    rows = [struct.unpack_from("<11I", data, i) for i in range(0, len(data), ENTRY)]
    return [(row[2], row[3:7], row[7:11]) for row in rows]


def main():
    if len(sys.argv) != 3:
        sys.exit("Pemakaian: check-lvts.py DEVICE_SRC SOC_TEMP_LVTS_STOCK")
    defs, funcs = generate(Path(sys.argv[1]))
    rows = ",\n".join("{%d, {%s}, {%s}}" % (n, ", ".join(map(str, s)), ", ".join(map(str, p)))
                      for n, s, p in stock_table(Path(sys.argv[2])))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "lvts-defs.inc").write_text(defs + "\n")
        (root / "lvts-funcs.inc").write_text(funcs + "\n")
        (root / "lvts-stock.inc").write_text(rows + "\n")
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-Wno-unused-function", "-fsanitize=address,undefined",
                        "-fno-sanitize=shift", "-I", root,
                        Path(__file__).with_name("lvts.c"), "-o", root / "check"], check=True)
        subprocess.run([root / "check"], check=True)


if __name__ == "__main__":
    main()
