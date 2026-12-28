#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji start sugov_ext dan wakeup sinkron MTK dari fungsi asli di host."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SCHED = "drivers/misc/mediatek/sched/"


def function(source, name, optional=False):
    match = re.search(r"^static [\w ]*\*?" + name + r"\([^;{}]*\)\n\{.*?^\}",
                      source, re.M | re.S)
    if not match:
        if optional:
            return ""
        raise ValueError(name)
    return match[0]


def main():
    device = Path(sys.argv[1])
    if (device / "kernel_device_modules-7.3").is_dir():
        device /= "kernel_device_modules-7.3"
    sugov = (device / SCHED / "sugov/cpufreq_sugov_main.c").read_text()
    fair = (device / SCHED / "fair.c").read_text()
    parts = [function(sugov, "sugov_update_rate_limits_sync", True),
             function(sugov, "sugov_start"),
             function(fair, "cfs_h_nr_delayed", True),
             function(fair, "mtk_wake_affine_idle")]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "sugov-start.inc").write_text("\n".join(parts))
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall",
                        "-Werror", "-I", root,
                        Path(__file__).with_name("sugov-start.c"),
                        "-o", root / "check"], check=True)
        failed = [case for case in ("hook", "lock", "sync")
                  if subprocess.run([root / "check", case]).returncode]
    if failed:
        sys.exit("GAGAL " + " ".join(failed))
    print("PASS urutan hook, kunci batas laju dan wakeup sinkron")


if __name__ == "__main__":
    main()
