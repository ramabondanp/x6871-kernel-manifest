#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Open a RAM dump from qemu_arm64.py --dump with drgn and show each CPU.

Use python3 -i to keep `prog` for more queries. Needs drgn from PyPI.
"""
import json
import mmap
from pathlib import Path
import struct
import subprocess
import sys

import drgn
from drgn.helpers.linux.pid import for_each_task
from drgn.helpers.linux.percpu import per_cpu

LLVM = Path.cwd() / "toolchain/bin"


def segments(data):
    """List (physical address, file offset, size) of each PT_LOAD entry."""
    if data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("Bukan ELF 64-bit little endian")
    start, = struct.unpack_from("<Q", data, 32)
    size, count = struct.unpack_from("<HH", data, 54)
    rows = [struct.unpack_from("<IIQQQQQQ", data, start + i * size) for i in range(count)]
    return [(row[4], row[2], row[5]) for row in rows if row[0] == 1 and row[5]]


def symbols(vmlinux):
    table = subprocess.check_output([LLVM / "llvm-nm", "--defined-only", vmlinux], text=True)
    return {row[2]: int(row[0], 16) for line in table.splitlines() if len(row := line.split()) == 3}


def vmcoreinfo(data, rows, syms, release):
    """GKI has no VMCOREINFO without kexec. Find the image and its KASLR offset in RAM."""
    base = syms["_text"]
    address, offset, _ = rows[0]
    banner = f"Linux version {release} (".encode()
    pos = -1
    while (pos := data.find(banner, pos + 1)) >= 0:
        # Copies in the log buffer fail the alignment check.
        start = pos - (syms["linux_banner"] - base)
        physical = start - offset + address
        if start < 0 or physical % 0x10000:
            continue
        voffset, = struct.unpack_from("<Q", data, start + syms["kimage_voffset"] - base)
        kaslr = (voffset + physical - base) % 2**64
        if kaslr < 1 << 39 and not kaslr % 0x10000:
            return (f"OSRELEASE={release}\nPAGESIZE=4096\nKERNELOFFSET={kaslr:x}\n"
                    f"SYMBOL(swapper_pg_dir)={syms['swapper_pg_dir'] + kaslr:x}\n"
                    f"NUMBER(VA_BITS)=39\nNUMBER(TCR_EL1_T1SZ)=0x19\n"
                    f"NUMBER(kimage_voffset)=0x{voffset:x}\nNUMBER(PHYS_OFFSET)=0x{address:x}\n")
    raise ValueError("Image kernel tidak ditemukan di RAM")


def open_dump(path, vmlinux, release):
    with open(path, "rb") as file:
        data = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)
    # Keep guest RAM only. The virt machine also lists its small flash and ROM regions.
    rows = [row for row in segments(data) if row[0] >= 0x40000000]
    prog = drgn.Program(drgn.Platform(drgn.Architecture.AARCH64))
    for address, offset, size in rows:
        def read(_address, count, position, _physical, offset=offset):
            return data[offset + position:offset + position + count]
        prog.add_memory_segment(address, size, read, True)
    prog.set_linux_kernel_custom(vmcoreinfo(data, rows, symbols(vmlinux), release), False)
    prog.load_debug_info([vmlinux])
    return prog


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Pemakaian: qemu_dump.py LAPORAN/ram-01.elf VMLINUX (dari ws)")
    dump = Path(sys.argv[1])
    report = json.loads((dump.parent / "report.json").read_text())
    prog = open_dump(dump, sys.argv[2], report["release"])
    print(prog["init_uts_ns"].name.release.string_().decode())
    for cpu in range(prog["nr_cpu_ids"].value_()):
        curr = per_cpu(prog["runqueues"], cpu).curr
        print(f"CPU {cpu}: pid={curr.pid.value_()} {curr.comm.string_().decode()}")
    print(f"tugas={sum(1 for _ in for_each_task(prog))}")
