#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji keseimbangan referensi dma-buf saat mtk_ccd melepas buffer kamera."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent
FUNCTIONS = ("mtk_ccd_buf_put", "mtk_ccd_buf_get_daddr", "mtk_ccd_buf_get_vaddr",
             "mtk_ccd_put_buffer", "mtk_ccd_get_buffer_fd", "mtk_ccd_put_fd",
             "mtk_ccd_put_buffer_fd")


def function(source, name):
    match = re.search(rf"^(?:static )?(?:void|int|dma_addr_t) \*?{name}\([^;{{}}]*\)\n{{\n.*?^}}\n",
                      source, re.M | re.S)
    if not match:
        raise ValueError(f"Fungsi {name} tidak ditemukan")
    return match[0]


def main():
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-ccd.py VENDOR_SRC")
    source = (Path(sys.argv[1]) / "mtkcam/camsys/remoteproc/mtk_ccd_mem.c").read_text()
    struct = re.search(r"^struct mtk_ccd_buf \{\n.*?^\};\n", source, re.M | re.S)
    if not struct:
        raise ValueError("struct mtk_ccd_buf tidak ditemukan")
    failed = False
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        (tmp / "ccd_funcs.inc").write_text(
            struct[0] + "\n".join(function(source, item) for item in FUNCTIONS))
        for cc in ("gcc", "clang"):
            sanitize = ["-fsanitize=address,undefined"] if cc == "gcc" else []
            subprocess.run([cc, "-std=gnu11", "-Wall", "-Wno-unused-but-set-variable", "-Werror",
                            *sanitize, "-I", tmp, HERE / "ccd-ref.c", "-o", tmp / cc], check=True)
            print(cc, flush=True)
            failed |= subprocess.run([tmp / cc]).returncode != 0
    if failed:
        sys.exit("GAGAL: referensi dma-buf tidak seimbang")
    print("OK: referensi dma-buf seimbang")


if __name__ == "__main__":
    main()
