#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji kebijakan bandwidth DRAM modem X6871 dari sumber lab full."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def extract(source, pattern):
    match = re.search(pattern, source, re.M | re.S)
    if not match:
        raise ValueError(pattern)
    return match[0]


def generate(lab):
    hif = lab / "kernel_device_modules-7.3/drivers/misc/mediatek/eccci/hif"
    policy = (hif / "md_spd_dvfs_method.c").read_text()
    qos = (hif / "md_spd_dvfs_fn.c").read_text()
    return "\n".join([
        extract(policy, r"^#define MAX_C_NUM .*?^struct dvfs_ref \{.*?^\};"),
        *(extract(policy, rf"^static const struct dvfs_ref s_{d}_dvfs_tbl_v5\[\].*?^\}};")
          for d in ("dl", "ul")),
        extract(qos, r"^static struct device_node \*np_node;.*?"
                     r"^static void qos_dram_init\(.*?^\}"),
        extract(policy, r"^static inline int get_speed_hint\(.*?^\}"),
        extract(policy, r"^static inline void apply_qos_dram_freq\(.*?^\}"),
        extract(policy, r"^static inline void spd_qos_method\(.*?^\}"),
    ])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-dpmaif.py LAB_FULL")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "dpmaif.inc").write_text(generate(Path(sys.argv[1])))
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-I", root, Path(__file__).with_name("dpmaif.c"),
                        "-o", root / "test"], check=True)
        subprocess.run([root / "test"], check=True)
