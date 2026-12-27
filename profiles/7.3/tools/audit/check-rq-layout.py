#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compare the runqueue clock layout in MGK and its scheduler consumers."""
import argparse
import re
import runpy
import subprocess
from pathlib import Path

CLOCKS = ("clock_task", "clock_task_mult", "clock_pelt", "clock",
          "lost_idle_time", "clock_update_flags", "clock_pelt_idle", "clock_idle")


def layout(dump):
    values = {}
    for entry in dump.split("\n\n"):
        name = re.search(r'DW_AT_name\s+\("([^"]+)"\)', entry)
        if not name:
            continue
        field = name[1]
        if field == "rq" and "DW_TAG_structure_type" in entry:
            prop = "byte_size"
        elif field in CLOCKS and "DW_TAG_member" in entry:
            prop = "data_member_location"
        else:
            continue
        value = re.search(rf"DW_AT_{prop}\s+\((0x[0-9a-f]+|[0-9]+)\)", entry)
        if value:
            values.setdefault(field, set()).add(int(value[1], 0))
    if any(len(v) != 1 for v in values.values()):
        raise ValueError(f"Layout tidak konsisten: {values}")
    return {k: next(iter(v)) for k, v in values.items()}


def check(root, dwarf, multiplier, *, full=False):
    expected = {"rq", *CLOCKS}
    if not multiplier:
        expected.remove("clock_task_mult")
    reference = None
    if full:
        kernel = root / "gki/cache/last_build/common"
        obj = root / "out_bazel_7.3/m2/obj"
    else:
        kernel = root / "out/common"
        obj = root / "out/obj"
    modules = ("scheduler", "cpufreq_sugov_ext", "mtk_core_ctl")
    for path in (kernel / "kernel/sched/core.o", *(obj / mod / f"{mod}.o" for mod in modules)):
        data = subprocess.check_output([dwarf, "--name=rq", "--show-children", path], text=True)
        fields = layout(data)
        if set(fields) != expected or (reference and fields != reference):
            raise ValueError(f"{path}: {fields}, acuan: {reference or expected}")
        reference = fields
    print(root.name, {k: hex(v) for k, v in reference.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("lab", type=Path)
    parser.add_argument("--full", action="store_true", help="Baca GKI dan objek OOT dari build full")
    parser.add_argument("--before", type=Path)
    args = parser.parse_args()
    tool = runpy.run_path(str(Path(__file__).with_name("toolchain.py")))["clang_tool"](".", "llvm-dwarfdump")
    if args.before:
        check(args.before, tool, False)
    check(args.lab, tool, True, full=args.full)
