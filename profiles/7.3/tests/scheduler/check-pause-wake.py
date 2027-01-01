#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji permintaan jeda CPU yang datang di setiap titik try_drain_rqs()."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent


def main():
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-pause-wake.py DEVICE_SRC")
    source = (Path(sys.argv[1]) / "drivers/misc/mediatek/sched/eas/core_pause.c").read_text()
    drain = re.search(r"^int __ref try_drain_rqs\(void \*data\)\n{\n.*?^}\n", source, re.M | re.S)
    if not drain:
        raise ValueError("Fungsi try_drain_rqs tidak ditemukan")
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        (tmp / "drain.inc").write_text(drain[0])
        subprocess.run(["gcc", "-std=gnu11", "-Wall", "-Werror", "-fsanitize=address,undefined",
                        "-I", tmp, HERE / "pause-wake.c", "-o", tmp / "uji"], check=True)
        sys.exit(subprocess.run([tmp / "uji"], timeout=30).returncode)


if __name__ == "__main__":
    main()
