#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji penanda jam antrean saat migrate_tasks() mengosongkan CPU yang dijeda."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent
PIN = ("assert_clock_updated", "rq_pin_lock", "rq_unpin_lock", "rq_repin_lock",
       "rq_lock", "rq_unlock")
DRAIN = ("detach_one_task_clone", "attach_tasks_clone", "rq_relock", "migrate_tasks")


def function(source, name):
    match = re.search(rf"^(?:static )?(?:inline )?\w[\w\s]*[\s*]{name}\([^;{{}}]*\)[^;{{}}]*\n{{\n.*?^}}\n",
                      source, re.M | re.S)
    if not match:
        raise ValueError(f"Fungsi {name} tidak ditemukan")
    return match[0]


def main():
    if len(sys.argv) != 3:
        sys.exit("Pemakaian: check-pause-clock.py DEVICE_SRC COMMON_SRC")
    device, common = map(Path, sys.argv[1:])
    sched = (common / "kernel/sched/sched.h").read_text()
    core = (common / "kernel/sched/core.c").read_text()
    drain = (device / "drivers/misc/mediatek/sched/eas/core_pause.c").read_text()
    version = re.search(r"^VERSION = (\d+)\nPATCHLEVEL = (\d+)", (common / "Makefile").read_text(), re.M)
    flags = re.findall(r"^#define RQCF_\w+\s+0x\d+$", sched, re.M)
    # CONFIG_SCHED_DEBUG hanya didefinisikan bila kernel target masih memilikinya.
    debug = re.search(r"^config SCHED_DEBUG$", (common / "lib/Kconfig.debug").read_text(), re.M)
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        (tmp / "flags.inc").write_text("\n".join(flags) + "\n")
        (tmp / "funcs.inc").write_text("\n".join(
            [function(sched, item) for item in PIN] + [function(core, "move_queued_task")]
            + ["/* drain */"] + [function(drain, item) for item in DRAIN]))
        subprocess.run(["gcc", "-std=gnu11", "-Wall", "-Wno-unused-function", "-Werror",
                        "-fsanitize=address,undefined", *(["-DCONFIG_SCHED_DEBUG"] if debug else []),
                        f"-DTARGET=KERNEL_VERSION({version[1]}, {version[2]}, 0)",
                        "-I", tmp, HERE / "pause-clock.c", "-o", tmp / "uji"], check=True)
        sys.exit(subprocess.run([tmp / "uji"], timeout=30).returncode)


if __name__ == "__main__":
    main()
