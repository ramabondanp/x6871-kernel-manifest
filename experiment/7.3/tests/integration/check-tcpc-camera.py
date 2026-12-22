#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji fungsi timer TCPC dan sensor suhu X6871 dari lab full."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def extract(path, names):
    source = path.read_text()
    for name in names.split():
        match = re.search(r"^(?:static )?(?:inline )?(?:void|int|bool|uint64_t) " +
                          name + r"\([^;{}]*\)\n\{.*?^\}", source, re.M | re.S)
        if not match:
            raise ValueError(f"{name} tidak ditemukan di {path.name}")
        yield match[0]


def generate(lab):
    usb = lab / "kernel_device_modules-7.3/drivers/misc/mediatek/typec/tcpc"
    cam = lab / "vendor/mediatek/kernel_modules/mtkcam/imgsensor/src-v4l2"
    main = cam / "common/s5khm6sx_mipi_raw/s5khm6sxmipiraw_Sensor.c"
    if ".get_temp = s5khm6sx_get_temp," not in main.read_text():
        raise ValueError("Callback suhu S5KHM6SX tidak terpasang")
    if not re.search(r"if \(ctx->subdrv->ops->get_temp\).*?devm_thermal_of_zone_register"
                     r"\(\s*dev, 0, ctx, &imgsensor_tz_ops\)", (cam / "adaptor-drv.c").read_text(), re.S):
        raise ValueError("Registrasi sensor 0 tidak ditemukan")
    yield from extract(usb / "tcpci_timer.c", """
        tcpc_get_timer_tick tcpc_get_and_clear_all_timer_tick tcpc_set_timer_tick
        tcpc_put_timer_vote tcpc_timer_expired tcpc_timer_call tcpc_start_timer
        tcpc_enable_lpm_timer tcpc_reset_timer_range tcpc_enable_timer tcpc_disable_timer
        tcpc_check_timer_tick_and_en tcpc_handle_timer_triggered""")
    yield from extract(usb / "tcpm.c", "tcpm_check_suspend_pending")
    yield from extract(cam / "adaptor-i2c.c", "adaptor_i2c_rd_u8")
    yield from extract(main, "s5khm6sx_get_temp")
    yield from extract(cam / "adaptor-drv.c", "imgsensor_get_temp")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-tcpc-camera.py LAB_FULL")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "callbacks.inc").write_text("\n".join(generate(Path(sys.argv[1]))))
        for flags in ([], ["-DIMGSENSOR_USE_PM_FRAMEWORK"]):
            subprocess.run([os.getenv("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                            *flags, "-I", root, Path(__file__).with_name("tcpc-camera.c"),
                            "-o", root / "check"], check=True)
            subprocess.run([root / "check"], check=True)
