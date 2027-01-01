#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji host untuk RM69220 X6871 dan urutan daya DRM v1 di lab full."""
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile


def function(source, name):
    match = re.search(r"^(?:static )?(?:noinline )?(?:void|int|unsigned int|u8|u32|uint32_t|bool|ssize_t) " +
                      name + r"\([^;{}]*\)\n\{.*?^\}", source, re.M | re.S)
    if not match:
        raise ValueError(name)
    return match[0]


def ordered(src, *items):
    start = 0
    for item in items:
        start = src.index(item, start) + len(item)


def check_tables(panel, tables):
    # SP09 .data+0x3e0, 126 perintah dengan jarak 128 byte.
    init = panel.split("lcm_init_table_a[] = {", 1)[1].split("};", 1)[0]
    data = bytearray()
    for row in re.findall(r"\{[^{}]+\{[^{}]*\}\}", init):
        cmd, count, *args = (int(x, 0) for x in re.findall(r"0x[0-9a-fA-F]+|[0-9]+", row))
        data.extend(struct.pack("<IB120s3x", cmd, count, bytes(args)))
    if hashlib.sha256(data).hexdigest() != "6bea1bea67fdbff032368e8d4cdbb9d585ac464bc8061770fc59529ad58d5de0":
        raise ValueError("Tabel inisialisasi berbeda dari SP09")

    # SP09 .rodata[0x3b0:0x1370] memuat 256 + 248 pasangan alpha.
    values = re.findall(r"0x[0-9a-fA-F]+", tables[tables.index("brightness_mapped_to_alpha_256"):])
    blob = struct.pack("<1008I", *(int(x, 16) for x in values))
    if hashlib.sha256(blob).hexdigest() != "21d8a148911acedd5774ff38d3638506c781fb883113b0b811552d5a8c2ef023":
        raise ValueError("Tabel alpha berbeda dari SP09")


def check_vfp(panel, dsi):
    """Mode panel tidak boleh dipotong oleh batas VFP driver DSI."""
    data = dsi.split("mt6895_dsi_driver_data = {", 1)[1].split("};", 1)[0]
    limit = int(re.search(r"\.max_vfp = (\w+)", data)[1], 0)
    # SP09 mt6895_dsi_driver_data+0x8c.
    if limit != 0x7ffe:
        raise ValueError(f"Batas VFP MT6895 {limit:#x} berbeda dari SP09")
    macros = dict(re.findall(r"^#define (VFP_\w+)\s+\((\d+)\)", panel, re.M))
    modes = re.findall(r"\.vsync_start = FRAME_HEIGHT \+ (VFP_\w+)", panel)
    if len(modes) != 4:
        raise ValueError(f"Mode panel yang terbaca {len(modes)}, seharusnya 4")
    for name in modes:
        if int(macros[name]) > limit:
            raise ValueError(f"{name}={macros[name]} melewati batas {limit}")


def generate(lab):
    drivers = lab / "kernel_device_modules-7.3/drivers"
    drm = drivers / "gpu/drm"
    panel = (drm / "panel/panel-rm69220-vdo-x6871.c").read_text()
    dsi = (drm / "mediatek/mediatek_v2/v1/mtk_dsi.c").read_text()
    ldo = (drivers / "regulator/tran_ldo.c").read_text()
    check_vfp(panel, dsi)
    ordered(function(dsi, "mtk_output_dsi_enable"), "mtk_dsi_panel_power(dsi, true)",
            "mtk_preconfig_dsi_enable(dsi)", "drm_panel_prepare(dsi->panel)",
            "!dsi->panel->prepared", "err_dsi_power_off:", "mtk_dsi_poweroff(dsi)",
            "err_panel_power_off:", "mtk_dsi_panel_power(dsi, false)")
    ordered(function(dsi, "mtk_output_dsi_disable"), "drm_panel_unprepare(dsi->panel)",
            "mtk_dsi_enter_ulps(dsi, false)", "mtk_dsi_poweroff(dsi)",
            "if (unprepare_panel)", "mtk_dsi_panel_power(dsi, false)")
    ordered(function(dsi, "mtk_dsi_send_switch_cmd"), "iris_switch(handle, mtk_crtc, dst_mode)",
            "mipi_dsi_dcs_write_gce_dyn")
    timing = function(dsi, "mtk_dsi_vdo_timing_change")
    if len(re.findall(r"mtk_dsi_send_switch_cmd\(dsi, handle, mtk_crtc, src_mode,\s*"
                      r"state->prop_val\[CRTC_PROP_DISP_MODE_IDX\]\)", timing)) != 2:
        raise ValueError("Periksa indeks mode Iris pada jalur HFP dan VFP")
    ordered(function(panel, "lcm_panel_init"), "iris_reset()", "GPIOD_OUT_HIGH",
            "gpiod_set_value(ctx->reset_gpio, 1)",
            "usleep_range(2000, 2100)", "gpiod_set_value(ctx->reset_gpio, 0)",
            "usleep_range(2000, 2100)", "gpiod_set_value(ctx->reset_gpio, 1)",
            "msleep(35)", "iris_enable(NULL)")
    ordered(panel, ".lcm_power_set = panel_ext_lcm_power_set", "panel_driver_status.dimming_status = 100")
    ordered(ldo, "if (i2cid == LDO6_I2C_ID)", "config.driver_data = devm_kmemdup",
            "devm_regulator_register")
    ordered(function(dsi, "mtk_dsi_io_cmd"), "case DSI_SET_BL:",
            "mtk_dsi_try_doze_backlight(dsi, panel_ext, handle,", "break;",
            "panel_ext->funcs->set_backlight_cmdq(", "case DSI_SET_BL_AOD:")
    ordered(function(panel, "lcm_probe"), "mtk_panel_ext_create(",
            "rm69220_register_display(ctx)")
    ordered(function(panel, "lcm_remove"), "rm69220_unregister_display(ctx)",
            "mipi_dsi_detach(")
    ordered(function(panel, "lcm_panel_init"), "iris_enable(NULL)",
            "push_init_table_cpu(ctx, lcm_init_table_a", "level = READ_ONCE(mapped_level)",
            "if (!ctx->error && level)",
            "lcm_dcs_write_seq(ctx, 0x51, level >> 8, level & 0xff)", "iris_set_valid(4)")
    notifier = (drm / "mediatek/mediatek_v2/mtk_disp_notify.h").read_text()
    events = notifier[notifier.index("enum {"):].split("};", 1)[0] + "};"
    init = panel[panel.index("static const struct LCM_setting_table lcm_init_table_a[]"):]
    init = init.split("};", 1)[0] + "};"
    tables = panel[panel.index("struct LCM_setting_table {"):
                   panel.index("static noinline void rm69220_cb_write")]
    check_tables(panel, tables)
    funcs = ["rm69220_cb_write", "push_table_cb", "rm69220_power_on",
             "rm69220_power_off", "panel_doze_enable", "panel_doze_disable",
             "lcm_name_show", "lcm_doze_backlight_show", "rm69220_init_doze_attr",
             "lcm_dimming_state_show", "lcm_dimming_state_store",
             "lcm_hbm_state_show", "lcm_hbm_state_store",
             "rm69220_register_display", "rm69220_unregister_display",
             "rm69220_init_mode", "push_init_table_cpu", "mtk_panel_ext_param_set",
             "panel_set_aod_light_mode",
             "panel_hbm_fill_alpha", "panel_hbm_set_cmdq", "rm69220_map_brightness",
             "rm69220_dim_speed", "rm69220_dim_modify", "lcm_setbacklight_cmdq"]
    return "\n".join([events, tables, init, *(function(panel, f) for f in funcs),
                      function(dsi, "mtk_dsi_try_doze_backlight"),
                      function(ldo, "tran_ldo_set_discharge")])


def generate_gamma(lab):
    drm = lab / "kernel_device_modules-7.3/drivers/gpu/drm/mediatek/mediatek_v2/v1"
    gamma = (drm / "mtk_disp_gamma.c").read_text()
    ordered(function(gamma, "disp_gamma_cfg_set_12bit_gammalut"),
            "disp_gamma_flush_sram(comp, GAMMA_USERSPACE)",
            "disp_gamma_apply_lut(comp, handle)", "mutex_unlock(&primary_data->data_lock)")
    ordered(function(gamma, "disp_gamma_config"), "mutex_lock(&primary_data->data_lock)",
            "disp_gamma_restore_lut(comp, handle)", "mutex_unlock(&primary_data->data_lock)")
    regs = re.findall(r"^#define\s+(?:DISP_GAMMA_SHADOW_SRAM|DISP_GAMMA_CFG|GAMMA_LUT_EN)\s+.*",
                      gamma, re.M)
    funcs = ["disp_gamma_select_sram", "disp_gamma_enable_lut",
             "disp_gamma_apply_lut", "disp_gamma_restore_lut"]
    return "\n".join([*regs, *(function(gamma, f) for f in funcs)])



def generate_hbm(lab):
    drm = lab / "kernel_device_modules-7.3/drivers/gpu/drm/mediatek/mediatek_v2/v1"
    dsi = (drm / "mtk_dsi.c").read_text()
    ordered(function(dsi, "mtk_output_dsi_disable"), "dsi->output_en = false;",
            "dsi->panel_hbm_hold = false;")
    crtc = (drm / "mtk_drm_crtc.c").read_text()
    names = ("__mtk_drm_crtc_send_panel_hbm", "mtk_drm_crtc_send_panel_hbm",
             "mtk_drm_crtc_set_panel_hbm")
    return "\n".join([re.search(r"#define PANEL_HBM_HOLD_MS.*", dsi)[0],
                      function(dsi, "mtk_dsi_panel_hbm_held"),
                      *(function(crtc, name) for name in names),
                      function(dsi, "mtk_dsi_set_panel_hbm"),
                      function((drm / "mtk_debug.c").read_text(), "mtkfb_set_panel_hbm")])


def generate_iris(lab):
    drm = lab / "kernel_device_modules-7.3/drivers/gpu/drm/mediatek/mediatek_v2/v1"
    timing, mode, lp, frc = ((drm / f"iris_{name}.c").read_text()
                             for name in ("timing_switch", "mode_switch", "lp", "frc"))
    ordered(function(lp, "_iris_video_abyp_exit"), "_iris_video_abyp_power(true)",
            "_iris_process_core_voltage(true)", "pcfg->prev_sw_n2m = 0",
            "iris_dtg_setting_update(NULL, true)", "iris_exit_abyp(false)",
            "_iris_process_core_voltage(false)")
    # SP09 menulis lewat protokol konversi dan tidak mengubah DPORT di mode video.
    ordered(function(lp, "_iris_process_core_voltage"), "iris_i2c_single_conver_ocp_write(")
    ordered(function(lp, "_iris_video_abyp_power"), "if (pcfg->iris_i2c_switch)",
            "iris_send_ipopt_cmds_i2c(IRIS_IP_SYS, regval.opt_id)")
    ordered(function((drm / "iris_pq.c").read_text(), "iris_dom_set"),
            "->rx_mode == DSI_OP_VIDEO_MODE)\n\t\treturn;", "iris_set_ipopt_payload_data(")
    ordered(function(mode, "iris_dport_output_mode"),
            "->tx_mode == DSI_OP_VIDEO_MODE)\n\t\treturn;", "iris_get_ipopt_payload_data(")
    proc = function(mode, "iris_mode_switch_proc")
    ordered(proc, "mode == IRIS_MODE_PT2RFB)", "iris_pmu_bsram_set(true)",
            "iris_pmu_dscu_set(true)", "iris_send_ipopt_cmds(IRIS_IP_DMA, 0xe8)",
            "iris_rfb_mode_enter(true)", "pcfg->rfb_in_video = true",
            "mode == IRIS_MODE_RFB2PT)", "iris_pt_mode_enter()",
            "pcfg->rfb_in_video = false", "mode == IRIS_MODE_PT_POST)",
            "iris_pmu_bsram_set(false)", "iris_pmu_dscu_set(false)")
    ordered(proc, "iris_frc_var_disp = 0;\n\t\t\tiris_frc_pt_switch_on = 0;",
            "mspwil_par.frc_from_pt =", "iris_ms_pwil_dma_update(&mspwil_par)")
    regs = re.findall(r"^#define (?:IRIS_DTG_ADDR|DTG_\w+)\s.*",
                      (drm / "iris_mode_switch.h").read_text(), re.M)
    switch = re.sub(r"\(switch_cmds->cmds, .*?\)", "(switch_cmds)",
                    function(timing, "_iris_switch"))
    unused = ("_iris_switch_clock_rate", "_iris_switch_freq", "_iris_switch_res",
              "iris_qsync_set", "iris_update_last_pt_timing_index")
    return "\n".join([*regs, "#define iris_pt_send_panel_cmd iris_dsi_send_cmds",
                      "#define IRIS_IF_LOGI() 0",
                      *(f"#define {name}(...) do {{ }} while (0)" for name in unused),
                      *(function(mode, name) for name in (
                          "iris_dtg_sw_n2m", "iris_dtg_n2m_update_cmd",
                          "iris_dtg_setting_update")),
                      function(frc, "iris_update_panel_ap_te"),
                      function(timing, "iris_is_abyp_timing"),
                      function(timing, "_iris_generate_switch_case"),
                      function(lp, "iris_abypass_switch_proc"), switch])


def generate_iris_send(lab):
    drm = lab / "kernel_device_modules-7.3/drivers/gpu/drm/mediatek/mediatek_v2/v1"
    ocp = (drm / "iris_lightup_ocp.c").read_text()
    names = ("iris_create_cmdq_handle", "iris_destory_cmdq_handle",
             "iris_vdo_mode_send_cmd_post", "iris_cmdq_batch_size", "iris_send_cmdq_cmds")
    return "\n".join(function(ocp, name) for name in names)


def generate_iris_abyp(lab):
    drm = lab / "kernel_device_modules-7.3/drivers/gpu/drm/mediatek/mediatek_v2/v1"
    lp = (drm / "iris_lp.c").read_text()
    return "\n".join(function(lp, name) for name in (
        "_iris_dphy_itf_check", "iris_mipi_abyp_switch", "_iris_exit_abyp"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-display.py LAB_FULL")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, source in (("display", generate), ("gamma", generate_gamma),
                             ("hbm", generate_hbm), ("iris", generate_iris),
                             ("iris-send", generate_iris_send),
                             ("iris-abyp", generate_iris_abyp)):
            (root / f"{name}.inc").write_text(source(Path(sys.argv[1])))
            subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                            "-I", root, Path(__file__).with_name(f"{name}.c"),
                            "-o", root / "check"], check=True)
            subprocess.run([root / "check"], check=True)
