#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji ukuran isi buffer pada mtk_cam_vb2_buf_prepare() isp7_1."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent


def function(path, name):
    match = re.search(rf"^static (?:inline )?\w[\w\s]*{name}\([^;{{}}]*\)\n{{\n.*?^}}\n",
                      path.read_text(), re.M | re.S)
    if not match:
        raise ValueError(f"Fungsi {name} tidak ditemukan")
    return match[0]


def main():
    if len(sys.argv) != 3:
        sys.exit("Pemakaian: check-buf-prepare.py VENDOR_SRC COMMON_SRC")
    driver = Path(sys.argv[1]) / "mtkcam/camsys/isp7_1/cam/mtk_cam-video.c"
    vb2 = Path(sys.argv[2]) / "include/media/videobuf2-core.h"
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        (tmp / "prepare.inc").write_text("\n".join((
            function(vb2, "vb2_set_plane_payload"), function(vb2, "vb2_get_plane_payload"),
            function(vb2, "vb2_plane_size"), function(driver, "mtk_cam_vb2_buf_prepare"))))
        subprocess.run(["gcc", "-std=gnu11", "-Wall", "-Werror", "-fsanitize=address,undefined",
                        "-I", tmp, HERE / "buf-prepare.c", "-o", tmp / "uji"], check=True)
        sys.exit(subprocess.run([tmp / "uji"]).returncode)


if __name__ == "__main__":
    main()
