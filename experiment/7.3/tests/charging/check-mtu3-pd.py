#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji host respons konfigurasi USB dan masa hidup kontrak PD MT6375."""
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
    drivers = lab / "kernel_device_modules-7.3/drivers"
    ep0 = (drivers / "usb/mtu3/mtu3_gadget_ep0.c").read_text()
    chip = (drivers / "misc/mediatek/typec/tcpc/tcpc_mt6375.c").read_text()
    probe = extract(chip, r"^static int mt6375_tcpc_probe\(.*?^\}")
    if not probe.index("mt6375_tcpc_init_irq(") < probe.index(
            "mt6375_bind_usb_pd(ddata, true);") < probe.index("err:"):
        raise ValueError("Publikasi kontrak harus setelah inisialisasi IRQ")
    for op in ("remove", "shutdown"):
        body = extract(chip, rf"^static void mt6375_tcpc_{op}\(.*?^\}}")
        if "mt6375_bind_usb_pd(ddata, false);" not in body.split("disable_irq(")[0]:
            raise ValueError(f"Kontrak masih terpublikasi saat {op}")
    extract(ep0, r"mtu->pd_config_reply = mtu3_pd_config_reply\(mtu, &setup\);\s+"
                 r"handled = forward_to_driver\(mtu, &setup\);\s+"
                 r"mtu->pd_config_reply = false;")
    return "\n".join([
        extract(ep0, r"^static DEFINE_SPINLOCK\(port0_pd_lock\);.*?"
                     r"^static bool mtu3_pd_config_reply\(.*?^\}"),
        extract(ep0, r"^static void ep0_write_pd_config\(.*?^\}"),
        extract(ep0, r"^static void ep0_tx_state\(.*?^\}"),
        extract(chip, r"^static void mt6375_bind_usb_pd\(.*?^\}"),
    ])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-mtu3-pd.py LAB_FULL")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "mtu3-pd.inc").write_text(generate(Path(sys.argv[1])))
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall",
                        "-Werror", "-pthread", "-I", root,
                        Path(__file__).with_name("mtu3-pd.c"), "-o", root / "check"],
                       check=True)
        subprocess.run([root / "check"], check=True)
