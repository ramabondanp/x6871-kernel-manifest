#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji format PCM dan keputusan pemulihan USB Audio dari lab full."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def extract(source, name):
    match = re.search(r"^(?:static )?(?:bool |void |struct usb_interface \*)" +
                      name + r"\([^;]*?\)\n\{.*?^\}", source, re.M | re.S)
    if not match:
        raise ValueError(name)
    return match[0]


def generate(directory):
    source = (directory / "quirks.c").read_text()
    dequeue = (directory / "xhci.c").read_text().split("static int xhci_urb_dequeue_(")[-1]
    if not (dequeue.index("usb_hcd_check_unlink_urb") < dequeue.index("td_on_ring(")
            < dequeue.index("xhci_mtk_uac_dequeue(")):
        raise ValueError("Urutan validasi unlink berubah")
    if "xhci_mtk_uac_dequeue" in extract(source, "xhci_trace_ep_urb_giveback"):
        raise ValueError("Giveback memicu reset")
    yield from re.findall(r"^(?:static )?unsigned int uac_(?:in|out)_(?:min|max)_\w+;|"
                          r"^static unsigned int uac_ctrl_timeout_ms = \d+;", source, re.M)
    for name in ("xhci_mtk_usb_update_sample_rate", "xhci_mtk_usb_update_format",
                 "xhci_mtk_usb_format_quirk", "xhci_mtk_deinit_snd_quirk",
                 "xhci_mtk_uac_intf", "xhci_mtk_uac_track", "xhci_mtk_uac_dequeue"):
        yield extract(source, name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-usb-audio.py LAB_FULL")
    path = Path(sys.argv[1]) / "kernel_device_modules-7.3/drivers/misc/mediatek/usb/usb_xhci"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "audio.inc").write_text("\n".join(generate(path)))
        subprocess.run([os.getenv("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-I", root, Path(__file__).with_name("usb-audio.c"), "-o", root / "test"],
                       check=True)
        subprocess.run([root / "test"], check=True)
