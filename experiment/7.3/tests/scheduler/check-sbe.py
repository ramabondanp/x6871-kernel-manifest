#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji keputusan SBE dari lab full. Argumen kedua opsional berupa mtk_sbe.ko SP09."""
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile


def generate(path):
    source = (path / "src/sbe_cpu_ctrl.c").read_text()
    for filename in ("sbe_base.h", "sbe_cpu_ctrl.h"):
        text = (path / "include" / filename).read_text()
        yield from re.findall(r"^#define SBE_DEFAULT_TARGET_FPS .*?$", text, re.M)
        yield from re.findall(r"^#define (?:SBE_PREFER_\w+|RENDER_LOADING_PEAK)\s+.+$", text, re.M)
    if "if (sbe_peak_reached(thr))" not in source:
        raise ValueError("Ambang tidak dipakai saat frame dimulai")
    yield re.search(r"enum SBE_ACTION_MASK \{.*?^\};",
                    (path / "include/sbe_usedext.h").read_text(), re.M | re.S)[0]
    for name in ("sbe_loading_j_percent", "sbe_core_ctl_enable"):
        yield re.search(r"^static int " + name + r" = \d+;", source, re.M)[0]
    for name in ("sbe_core_ctl_active", "sbe_request_cores", "sbe_peak_reached",
                 "sbe_core_ctl_ignore_vip_task"):
        yield re.search(r"^(?:static )?(?:bool|void) " + name + r"\([^;]*?\)\n\{.*?^\}",
                        source, re.S | re.M)[0]


def compare_stock(module, cases):
    from elftools.elf.elffile import ELFFile
    from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
    from unicorn.arm64_const import UC_ARM64_REG_X21, UC_ARM64_REG_X8, UC_ARM64_REG_PC

    digest = "0180f69766521e95840ecec8d80b52f99eef24ce4b2312dc8d2f8a7e16083824"
    if hashlib.sha256(module.read_bytes()).hexdigest() != digest:
        raise ValueError("Modul SBE tidak cocok dengan stock 165SP09")
    cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    cpu.mem_map(0, 0x40000)
    with module.open("rb") as stream:
        cpu.mem_write(0, ELFFile(stream).get_section_by_name(".text").data())
    # After the relocated load of sbe_loading_j_percent, replay the multiply,
    # division and three tests in sbe_do_frame_start.
    task = 0x30000
    cpu.reg_write(UC_ARM64_REG_X21, task)
    for case in cases:
        fps, pct, count, peak, skip, result = map(int, case.split())
        cpu.mem_write(task + 0x40, struct.pack("<I", fps))
        cpu.mem_write(task + 0x380, struct.pack("<I", 1 - skip))
        cpu.mem_write(task + 0x39c, struct.pack("<II", 8 * peak, count))
        cpu.emu_start(0x7e70, 0x7e74)
        cpu.reg_write(UC_ARM64_REG_X8, pct)
        cpu.emu_start(0x7e78, 0x7ea0)
        for _ in range(6):
            pc = cpu.reg_read(UC_ARM64_REG_PC)
            if pc in (0x7eb8, 0x7f74):
                break
            cpu.emu_start(pc, 0x7eb8, count=1)
        pc = cpu.reg_read(UC_ARM64_REG_PC)
        if pc != (0x7eb8 if result else 0x7f74):
            raise AssertionError((case, hex(pc)))
    print(f"PASS stock SP09: {len(cases)} decisions")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Pemakaian: check-sbe.py LAB_FULL [STOCK_MTK_SBE_KO]")
    sbe = Path(sys.argv[1]) / "kernel_device_modules-7.3/drivers/misc/mediatek/performance/sbe"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "sbe.inc").write_text("\n".join(generate(sbe)))
        subprocess.run([os.getenv("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-I", root, Path(__file__).with_name("sbe.c"), "-o", root / "test"],
                       check=True)
        cases = subprocess.check_output([root / "test"], text=True).splitlines()
        print(f"PASS SBE: {len(cases)} decisions, core requests and VIP cleanup")
        if len(sys.argv) == 3:
            compare_stock(Path(sys.argv[2]), cases)
