#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Ambil fungsi Iris dari lab untuk modul uji QEMU."""
from pathlib import Path
import re
import runpy
import sys

function = runpy.run_path(str(Path(__file__).with_name("check-display.py")))["function"]
drm = Path(sys.argv[1]) / "kernel_device_modules-7.3/drivers/gpu/drm/mediatek/mediatek_v2/v1"
mode = (drm / "iris_mode_switch.c").read_text()
print(re.search(r"^#define IRIS_FRC_CMD_PAYLOAD_LENGTH.*", mode, re.M)[0])
for file, names in (
    ("i2c", "iris_i2c_send_msg"),
    ("lightup_ocp", """iris_create_cmdq_handle iris_destory_cmdq_handle
     iris_cmdq_batch_size iris_send_cmdq_cmds iris_send_noncmdq_cmds
     _iris_dsi_send_cmds _iris_add_cmd_payload _iris_dsi_write_mult_vals _iris_i2c_write_mult_vals
     _iris_ocp_write_mult_vals iris_ocp_write_mult_vals"""),
    ("lp", "_iris_video_abyp_power iris_abyp_power_down _iris_process_core_voltage _iris_video_abyp_exit"),
    ("mode_switch", """iris_frc_cmd_payload_init iris_frc_cmd_payload_release
     iris_frc_reg_add iris_mcu_sw_reset iris_pwil_mode_enter
     iris_rfb_mode_enter iris_pt_mode_enter iris_mode_switch_proc"""),
):
    source = (drm / f"iris_{file}.c").read_text()
    for name in names.split():
        body = function(source, name)
        if not body.startswith("static "):
            print(body.split("\n{", 1)[0] + ";")
        print(body)
