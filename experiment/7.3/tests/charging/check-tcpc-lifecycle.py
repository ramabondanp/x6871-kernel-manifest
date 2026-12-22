#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji host kontrak PD, cleanup TCPC dan pembersihan rt_pd_manager."""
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
    tcpc = lab / "kernel_device_modules-7.3/drivers/misc/mediatek/typec/tcpc"
    core = (tcpc / "tcpci_core.c").read_text()
    snk = (tcpc / "pd_policy_engine_snk.c").read_text()
    rpmd = (tcpc / "rt_pd_manager.c").read_text()
    unregister = extract(core, r"^void tcpc_device_unregister\(.*?^\}")
    release = extract(core, r"^static void tcpc_device_release\(.*?^\}")
    if "tcpc_device_cleanup(tcpc);" not in unregister or \
            "tcpc_device_cleanup(tcpc);" not in release:
        raise ValueError("Tcpc unregister/release tidak memanggil cleanup")
    if "tcpc_device_cleanup(tcpc);" not in unregister.split("device_unregister(&tcpc->dev)", 1)[0]:
        raise ValueError("Cleanup harus sebelum device_unregister")
    if core.index("INIT_DELAYED_WORK(&tcpc->bat_update_work") > core.index("pd_core_init(tcpc)"):
        raise ValueError("Work baterai harus siap sebelum inisialisasi PD")
    return "\n".join([
        extract(core, r"^static void tcpc_device_cleanup\(.*?^\}"),
        extract(snk, r"^void pe_snk_evaluate_capability_entry\(.*?^\}"),
        extract(rpmd, r"^static void rt_pd_manager_remove_helper\(.*?^\}"),
    ])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-tcpc-lifecycle.py LAB_FULL")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "lifecycle.inc").write_text(generate(Path(sys.argv[1])))
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-I", root, Path(__file__).with_name("tcpc-lifecycle.c"),
                        "-o", root / "check"], check=True)
        subprocess.run([root / "check"], check=True)

        core = (Path(sys.argv[1]) / "kernel_device_modules-7.3/drivers/misc/mediatek"
                / "typec/tcpc/tcpci_core.c").read_text()
        block = core[core.index("struct tcp_notifier_block_wrapper {"):
                     core.index("EXPORT_SYMBOL(unregister_tcp_dev_notifier)")]
        (root / "notifier.inc").write_text("#define EXPORT_SYMBOL(name)\n" + block)
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-I", root, Path(__file__).with_name("tcpc-notifier.c"),
                        "-o", root / "notifier"], check=True)
        subprocess.run([root / "notifier"], check=True)
        print("PASS TCPC: 8 kegagalan alokasi, dua pemilik dan registrasi ulang")
