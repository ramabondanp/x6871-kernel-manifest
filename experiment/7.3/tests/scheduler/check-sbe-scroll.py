#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Bandingkan klasifikasi scroll SBE dengan mtk_sbe.ko 165SP09."""
import hashlib
import itertools
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
from typing import NamedTuple


class Case(NamedTuple):
    history: int = 6
    count: int = 6
    recent: int = 6
    age: int = 12_000_000_000
    duration: int = 1_000_000_000
    fps: int = 60
    percent: int = 20
    frames: int = 60
    jank: int = 0
    cap: int = 20
    cpu: int = 60
    rescue: int = 0
    skip: int = 0
    boost: int = 0
    enhance: int = 15
    enabled: int = 1
    dynamic: int = 1


def cases():
    for fps, pct, duration in itertools.product(
            [60, 90, 120, 144], [0, 10, 20, 50, 100],
            [0, 800_000_000, 800_099_999, 800_100_000, 1_000_000_000, 1_600_000_000]):
        expected = (duration // 100000) // (10000 // fps)
        edge = ((pct + 1) * expected + 99) // 100
        for jank in sorted({0, max(0, edge - 1), edge, edge + 1}):
            yield Case(fps=fps, percent=pct, duration=duration, frames=expected, jank=jank)
    for history in [4, 6, 8, 10]:
        for count in range(history + 1):
            for recent in sorted({count, min(count, history // 2 - 1), min(count, history // 2)}):
                for age in [11_999_999_999, 12_000_000_000, 12_000_000_001]:
                    yield Case(history, count, recent, age, jank=13)
            for cap, cpu in itertools.product([10, 20, 30, 90], [20, 166, 167]):
                yield Case(history, count, count, cap=cap, cpu=cpu)
            for rescue in [0, 2, 3, 7, 10, 20, 80]:
                yield Case(history, count, count, rescue=rescue, frames=100)
    for enhance, dynamic, cap in itertools.product([0, 15, 60], [0, 1], [20, 30]):
        yield Case(dynamic=dynamic, enhance=enhance, cap=cap)
    for skip, boost, enabled, jank, enhance in itertools.product(
            [0, 1], [0, 1], [0, 1], [0, 13], [15, 60]):
        yield Case(skip=skip, boost=boost, enabled=enabled, jank=jank, enhance=enhance, cap=30)


def generate(path):
    src = (path / "src/sbe_cpu_ctrl.c").read_text()
    header = (path / "include/sbe_cpu_ctrl.h").read_text()
    yield from re.findall(r"^#define RENDER_LOADING_.*$", header, re.M)
    yield from re.findall(r"^#define (?:NSEC_PER_HUSEC|SBE_SCROLL_WINDOW_NS|SBE_LONG_SCROLL_100US) .*",
                          src, re.M)
    yield re.search(r"^static int nsec_to_100usec\(.*?^\}", src, re.M | re.S)[0]
    begin = src.index("static bool sbe_recent_scrolls(")
    end = src.index("thr->affinity_task_mask = 0;", src.index("int sbe_calculate_dy_enhance("))
    yield src[begin:end] + "return result;\n}"


def run_host(path, inputs):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "scroll.inc").write_text("\n".join(generate(path)))
        subprocess.run([os.getenv("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-Wno-unused-variable", "-Wno-unused-but-set-variable", "-I", root,
                        Path(__file__).with_name("sbe-scroll.c"), "-o", root / "test"], check=True)
        data = "".join(" ".join(map(str, case)) + "\n" for case in inputs)
        output = subprocess.check_output([root / "test"], text=True, input=data)
        return list(map(int, output.split()))


def compare_stock(module, results):
    from elftools.elf.elffile import ELFFile
    from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
    from unicorn.arm64_const import UC_ARM64_REG_PC as PC, UC_ARM64_REG_SP as SP, UC_ARM64_REG_X0 as X0

    digest = "0180f69766521e95840ecec8d80b52f99eef24ce4b2312dc8d2f8a7e16083824"
    if hashlib.sha256(module.read_bytes()).hexdigest() != digest:
        raise ValueError("Perlu modul mtk_sbe.ko 165SP09")
    cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    cpu.mem_map(0, 0x50000)
    with module.open("rb") as stream:
        elf = ELFFile(stream)
        text = bytearray(elf.get_section_by_name(".text").data())
        # Resolve the page and low offset of the module parameter loads.
        bss = 0x40000
        for rel in elf.get_section_by_name(".rela.text").iter_relocations():
            pc = rel["r_offset"]
            if not 0x9608 <= pc < 0x9e54:
                continue
            sym = elf.get_section_by_name(".symtab").get_symbol(rel["r_info_sym"])
            if sym["st_shndx"] != elf.get_section_index(".bss"):
                continue
            insn, = struct.unpack_from("<I", text, pc)
            offset = rel["r_addend"] + sym["st_value"]
            assert 0 <= offset < 4096 and not offset % 4
            if rel["r_info_type"] == 275:  # ADR_PREL_PG_HI21
                delta = (bss >> 12) - (pc >> 12)
                insn |= ((delta & 3) << 29) | ((delta >> 2) << 5)
            elif rel["r_info_type"] == 285:  # LDST32_ABS_LO12_NC
                insn |= (offset >> 2) << 10
            else:
                raise ValueError(rel)
            struct.pack_into("<I", text, pc, insn)
    cpu.mem_write(0, bytes(text))

    def intercept(uc, pc, size, data):
        if pc in (0x9bc0, 0x9bc4):
            uc.emu_stop()
            return
        if pc == 0x96c8:
            uc.reg_write(X0, 30_000_000_000)
        uc.reg_write(PC, pc + 4)

    # Stop on early exit and stub only the clock and trace calls.
    for addr in [0x9bc0, 0x9bc4, 0x96c8, 0x97d8, 0x97f0, 0x9958, 0x9a04]:
        cpu.hook_add(UC_HOOK_CODE, intercept, begin=addr, end=addr)
    task = 0x30000
    head = task + 0x410
    first = 0x31000

    def put(addr, fmt, *values):
        cpu.mem_write(addr, struct.pack("<" + fmt, *values))

    observed = []
    for c, port in results.items():
        put(bss + 0x8dc, "I", 50)
        put(bss + 0x8e4, "I", c.enabled)
        put(bss + 0x8f0, "I", c.history)
        put(bss + 0x93c, "4I", 18, 30, 90, c.percent)
        put(task + 0x40, "I", c.fps)
        put(task + 0x10, "I", c.enhance)
        put(task + 0x37c, "3I", c.dynamic, 1 - c.skip, c.boost)
        put(task + 0x39c, "i", -1)
        put(task + 0x3d8, "Q", 10**9 // c.fps)
        put(head, "Q", first if c.count else head)
        for i in range(c.count):
            addr = first + i * 256
            put(addr, "Q", addr + 256 if i + 1 < c.count else head)
            put(addr + 0x20, "Q", 30_000_000_000 - (c.age if i < c.recent else 15_000_000_000))
            put(addr + 0x30, "Q5I", c.duration, c.frames, c.frames * (10 if i else c.cap),
                c.frames * (20 if i else c.cpu), 0 if i else c.jank, int(not i and c.rescue > 0))
            put(addr + 0x68, "I", 0 if i else c.rescue)
        cpu.reg_write(SP, 0x2f000)
        cpu.reg_write(X0, task)
        cpu.emu_start(0x95e4, 0x9b78, count=10000)
        assert cpu.reg_read(PC) in (0x9b78, 0x9bc0, 0x9bc4)
        stock, = struct.unpack("<i", cpu.mem_read(task + 0x39c, 4))
        observed.append(stock)
        if port != stock:
            raise AssertionError((c, port, stock))
    print(f"PASS stock SP09: {len(results)} scroll decisions")
    return observed


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Pemakaian: check-sbe-scroll.py LAB_FULL [STOCK_MTK_SBE_KO]")
    sbe = Path(sys.argv[1]) / "kernel_device_modules-7.3/drivers/misc/mediatek/performance/sbe"
    expected = {Case(dynamic=0, cap=30): 4, Case(dynamic=1, cap=30): 2,
                Case(jank=12): 2, Case(jank=13): 8, Case(recent=2): -1,
                Case(recent=3): 2, Case(age=12_000_000_001): -1,
                Case(skip=1, jank=13): 0, Case(boost=1): 4, Case(cap=10): 1,
                Case(duration=800_099_999, jank=30): 2, Case(duration=800_100_000, jank=30): 8}
    inputs = list(dict.fromkeys([*expected, *cases()]))
    results = dict(zip(inputs, run_host(sbe, inputs), strict=True))
    for case, value in expected.items():
        assert results[case] == value, (case, results[case], value)
    # Encode the early return (-1) as zero. Check all cases even without the module.
    digest = hashlib.sha256(bytes(value + 1 for value in results.values())).hexdigest()
    assert digest == "1d76222a13f32ca55dc59d55de5766d8d8e7c3e7008d6acc6ab02a567a219771"
    print(f"PASS SBE: {len(results)} scroll decisions")
    if len(sys.argv) == 3:
        compare_stock(Path(sys.argv[2]), results)
