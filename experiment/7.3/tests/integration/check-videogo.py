#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji ambang laju adaptif dan hitungan instans VideoGo dari lab full."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def generate(source):
    for name in ("is_transcoding", "videogo_process_data"):
        fn = re.search(r"^static int " + name + r"\([^;{}]*\)\n\{.*?^\}", source, re.M | re.S)
        if not fn:
            raise ValueError(name)
        yield fn[0]
    gate = re.search(r"int total_vdec_target_fps = .*?if \((.*?)\) \{", source, re.S)
    if not gate:
        raise ValueError("Syarat playback tidak ditemukan")
    body = gate[0].split("if (", 1)[0]
    yield "static bool playback(void)\n{\n" + body + "return " + gate[1] + ";\n}"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-videogo.py LAB_FULL")
    video = Path(sys.argv[1]) / "kernel_device_modules-7.3/drivers/misc/mediatek/videogo"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "linux").mkdir()
        (root / "linux/list.h").write_text("/* List primitives from the host test. */\n")
        source = (video / "videogo_driver.c").read_text()
        (root / "callbacks.inc").write_text("\n".join(generate(source)))
        subprocess.run([os.getenv("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-I", root, "-I", video, Path(__file__).with_name("videogo.c"),
                        "-o", root / "videogo"], check=True)
        subprocess.run([root / "videogo"], check=True)
