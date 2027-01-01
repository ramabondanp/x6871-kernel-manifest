// SPDX-License-Identifier: GPL-2.0-only
/* Jalankan alur driver dengan transport, register dan GPIO tiruan. */
#include <linux/module.h>
#include <linux/i2c.h>
#include <linux/delay.h>
#include <linux/slab.h>
#include <linux/workqueue.h>

#define IRIS_LOGE(...) do {} while (0)
#define IRIS_LOGD IRIS_LOGE
#define IRIS_LOGI IRIS_LOGE
#define IRIS_LOGW IRIS_LOGE
#define DDPPR_ERR IRIS_LOGE
#define DDPINFO IRIS_LOGE
#define CHECK(x) do { if (!(x)) { pr_err("IRIS FAIL %d\n", __LINE__); return -EINVAL; } } while (0)
enum dsi_cmd_set_state { DSI_CMD_SET_STATE_HS, DSI_CMD_SET_STATE_LP };
enum { PARAM_PARSED, PARAM_PREPARED, MIPI_DSI_MODE_LPM, MIPI_DSI_GENERIC_LONG_WRITE,
	PATH_I2C, PATH_DSI, DSI_OP_VIDEO_MODE, DSI_OP_CMD_MODE, PT_MODE, RFB_MODE, FRC_MODE,
	IRIS_MODE_PT2RFB, IRIS_MODE_RFB2PT, IRIS_MODE_PT_POST, IRIS_MODE_FRC_PREPARE,
	IRIS_MODE_RFB2FRC, IRIS_MODE_FRC2RFB, IRIS_MODE_RFB_PREPARE, IRIS_MODE_FRC_POST,
	IRIS_MODE_RFB_PREPARE_DELAY, IRIS_MODE_RFB_POST, IRIS_MODE_FRC_CANCEL,
	IRIS_FRC_MIF_ADDR, FRCC_CTRL_REG8, FRCC_REG_SHDW, IRIS_IP_DMA, IRIS_IP_SYS,
	ID_SYS_PMU_CTRL, ANALOG_BYPASS_MODE, PASS_THROUGH_MODE };
struct iris_cmd_desc {
	struct { int type; const void *tx_buf; size_t tx_len; } msg;
	bool last_command;
};
struct iris_cmd_set { int count, state; struct iris_cmd_desc *cmds; };
struct iris_ocp_cmd { u8 cmd[196]; u32 cmd_len; };
struct cmdq_pkt { int words; };
struct drm_crtc { int dummy; };
enum { CLIENT_CFG, CLIENT_DSI_CFG };
struct mtk_drm_crtc {
	int enabled;
	struct { int params; } *panel_ext;
	struct { struct cmdq_client *client[2]; } gce_obj;
};
static struct mtk_drm_crtc crtc_mock = { .enabled = 1 };
static struct comp { struct mtk_drm_crtc *mtk_crtc; } comp = { &crtc_mock };
static struct dsi { int mode_flags; } dsi;
static struct iris_cfg {
	struct drm_crtc *crtc;
	struct comp *mtk_comp;
	struct dsi *dsi_dev;
	int split_pkt_size, valid, rx_mode, tx_mode, pwil_mode, switch_mode;
	int frc_enable, frc_setting, frc_setting_ready, dual_setting, dual_test;
	int osd_enable, iris_osd_autorefresh_enabled, rfb_in_video, dynamic_vfr;
	int mcu_running, mcu_code_downloaded, mipi2_pwr_st, iris_i2c_switch;
	int prev_sw_n2m, iris_initialized;
	struct { int abypass_mode; } abypss_ctrl;
	struct { bool dynamic_power; } lp_ctrl;
	atomic_t video_update_wo_osd;
} cfg = { .mtk_comp = &comp, .dsi_dev = &dsi, .valid = PARAM_PREPARED,
	.split_pkt_size = 200, .frc_enable = 1, .rx_mode = DSI_OP_VIDEO_MODE,
	.tx_mode = DSI_OP_VIDEO_MODE, .iris_i2c_switch = 1 };
static int fail_alloc, flushes, destroys, stops, starts, transfers, flush_error;
static int g_mobile_log, iris_w_path_select = PATH_DSI, i2c_error, fail_pkt;
static struct cmdq_pkt pkt;
static void send_words(struct comp *c, struct cmdq_pkt *p, void *buf, size_t len, int state)
{
	p->words += len / 4;
	transfers++;
}
static void video(struct cmdq_pkt *p, struct comp *c, const void *buf, size_t len, int state)
{
	send_words(c, p, (void *)buf, len, state);
}
static struct iris_mtk_dsi_op {
	typeof(send_words) *transfer;
	typeof(video) *transfer_vdo2cmd;
} ops = { send_words, video };
#define iris_get_cfg() (&cfg)
#define iris_get_mtk_dsi_op() (&ops)
#define to_mtk_crtc(c) ((void)(c), &crtc_mock)
#define cmdq_pkt_create(cl) ((void)(cl), fail_pkt ? NULL : &pkt)
static int submit_packet(struct cmdq_pkt *p);
#define cmdq_pkt_flush submit_packet
#define cmdq_pkt_destroy(p) (destroys++)
#define mtk_crtc_is_connector_enable(...) false
#define mtk_crtc_is_frame_trigger_mode(...) false
#define mtk_crtc_with_sub_path(...) false
#define mtk_drm_idlemgr_kick IRIS_LOGE
#define mtk_crtc_wait_frame_done IRIS_LOGE
#define cmdq_pkt_clear_event IRIS_LOGE
#define cmdq_pkt_set_event IRIS_LOGE
#define cmdq_pkt_wfe IRIS_LOGE
#define mtk_drm_crtc_analysis IRIS_LOGE
#define mtk_drm_crtc_dump IRIS_LOGE
#define mtk_ddp_comp_io_cmd(...) (stops++)
#define iris_vdo_mode_send_cmd_post(...) (starts++)
#define mipi_dsi_generic_write(dev, ...) ((void)(dev), -EIO)
#define iris_disable_ulps(...) false
#define iris_enable_ulps(path, flag) ((void)(flag))
#define iris_i2c_ocp_write(p, n, burst) ((void)(burst), i2c_error)
#undef kvcalloc
#undef kvmalloc_array
#define kvcalloc(n, size, flags) (fail_alloc && !--fail_alloc ? NULL : kcalloc(n, size, flags))
#define kvmalloc_array(n, size, flags) kvcalloc(n, size, flags)

struct iris_update_regval { u32 ip, opt_id, mask, value; };
static u32 voltage[3];
static struct iris_cmd_desc desc = { .msg = { 0, voltage, sizeof(voltage) } };
static struct iris_ip_opt { struct iris_cmd_desc *cmd; } opt = { &desc };
static int voltage_calls, voltage_error, dma_error, exits, wires;
#define iris_find_ip_opt(...) (&opt)
#define iris_update_bitmask_regval_nonread(r, b) ((void)(r))
#define iris_send_ipopt_cmds(ip, id) ((ip) == IRIS_IP_DMA ? dma_error : i2c_error)
#define iris_send_ipopt_cmds_i2c iris_send_ipopt_cmds
#define iris_i2c_single_conver_ocp_write(p, n) ((void)(p), ++voltage_calls == 1 ? voltage_error : 0)
#define iris_send_one_wired_cmd(...) (wires++)
#define iris_exit_abyp(...) (exits++, 0)
#define iris_dtg_setting_update IRIS_LOGE
#define iris_lightup IRIS_LOGE
#define iris_psf_mif_dyn_addr_set IRIS_LOGE
#define iris_dynamic_power_set IRIS_LOGE
#define iris_abyp_register_dump IRIS_LOGE
#define iris_reset_chip IRIS_LOGE
#undef mdelay
#define mdelay IRIS_LOGE
#define usleep_range IRIS_LOGE

static int *frc_setting, iris_frc_var_disp, iris_frc_var_disp_dual, iris_frc_var_disp_dbg;
static int iris_frc_pt_switch_on, iris_frc_pt_switch_on_dbg, iris_mcu_enable;
static int iris_frc_fallback_disable, iris_dport_output_toggle, iris_val_frcc_reg8;
static struct { int frc_var_disp, frc_pt_switch_on, cmd_disp_on, frc_from_pt; } mspwil_par;
static u32 *iris_frc_cmd_payload;
static int iris_frc_cmd_payload_count;
static void prepare_regs(void);
#define iris_frc_mode_prepare prepare_regs
#define iris_frc_setting_check() true
#define iris_mspwil_par_clean IRIS_LOGE
#define iris_ulps_source_sel IRIS_LOGE
#define iris_pmu_frc_set IRIS_LOGE
#define iris_pmu_bsram_set IRIS_LOGE
#define iris_pmu_dscu_set IRIS_LOGE
#define iris_frc_dsc_setting IRIS_LOGE
#define iris_pwil_frc_ratio_and_01phase_set IRIS_LOGE
#define iris_ms_pwil_dma_update IRIS_LOGE
#define iris_ms_pwil_ocp_update(force, b) ((void)(force))
#define iris_dtg_te_n2m_mode IRIS_LOGE
#define iris_scaler_filter_ratio_get IRIS_LOGE
#define iris_load_mcu IRIS_LOGE
enum { IRIS_SYS_ADDR, MCU_SW_RESET };
static struct i2c_client client;
static struct i2c_client *iris_i2c_handle = &client;
static int results[3], attempts, recoveries;
#define i2c_transfer(adapter, msgs, len) ((void)(adapter), results[attempts++])
#define i2c_recover_bus(...) (recoveries++)
#undef udelay
#define udelay IRIS_LOGE
#define iris_dport_output_mode IRIS_LOGE
static int pwil_error;
#define iris_set_pwil_mode(...) pwil_error
#define iris_pwil_sdr2hdr_resolution_set IRIS_LOGE
#define iris_peaking_level_set IRIS_LOGE
#define iris_proxy_mcu_stop IRIS_LOGE
#define iris_rfb_mode_prepare IRIS_LOGE
#define iris_frc_exit_buf IRIS_LOGE
#define iris_psf_mif_efifo_set IRIS_LOGE
#define iris_mcu_is_stop() true
#define iris_pwil_cmd_disp_mode_set IRIS_LOGE
#define iris_i3c_status_get() false
#include "iris.inc"

static int pairs = 128;
static void prepare_regs(void)
{
	int i;

	for (i = 0; i < pairs; i++)
		iris_frc_reg_add(i, i + 1, false);
}

/* Model selesai terlambat. Salin isi sebelum pengirim melepas paket. */
static bool async_trial;
static int completion_status, completed_words, queued_words;
static DECLARE_COMPLETION(gate);

static void finish(struct work_struct *work)
{
	wait_for_completion(&gate);
	completed_words = queued_words;
	completion_status = -ETIMEDOUT;
}
static DECLARE_WORK(callback, finish);

static int submit_packet(struct cmdq_pkt *p)
{
	flushes++;
	if (async_trial && !flush_error) {
		queued_words = p->words;
		schedule_work(&callback);
	}
	return flush_error;
}

static int __init test_iris(void)
{
	int i, ret;
	static u32 words[960];
	static struct i2c_msg msgs[10];

	results[0] = 5;
	CHECK(iris_i2c_send_msg(msgs, 10) == -EIO && attempts == 1 && !recoveries);
	attempts = 0;
	results[0] = 0;
	results[1] = -EAGAIN;
	results[2] = 10;
	CHECK(!iris_i2c_send_msg(msgs, 10) && attempts == 3 && recoveries == 2);
	attempts = recoveries = 0;
	results[2] = -ETIMEDOUT;
	CHECK(iris_i2c_send_msg(msgs, 10) == -ETIMEDOUT && attempts == 3);
	attempts = 0;
	memset(results, 0, sizeof(results));
	CHECK(iris_i2c_send_msg(msgs, 10) == -EIO && attempts == 3);
	iris_mcu_enable = 1;

	cfg.abypss_ctrl.abypass_mode = ANALOG_BYPASS_MODE;
	i2c_error = -EIO;
	iris_abyp_power_down();
	CHECK(!wires && !_iris_video_abyp_exit(0) && !voltage_calls && !exits);
	iris_w_path_select = PATH_I2C;
	CHECK(iris_ocp_write_mult_vals(2, words) == -EIO);
	iris_w_path_select = PATH_DSI;
	i2c_error = 0;
	voltage_error = -EIO;
	CHECK(!_iris_video_abyp_exit(0) && voltage_calls == 2 && !exits);
	voltage_error = voltage_calls = 0;
	dma_error = -EIO;
	CHECK(!_iris_video_abyp_exit(0) && voltage_calls == 2 && !exits);
	dma_error = 0;
	CHECK(_iris_video_abyp_exit(0) && exits == 1);
	cfg.pwil_mode = PT_MODE;
	dma_error = -EIO;
	CHECK(iris_mode_switch_proc(IRIS_MODE_PT2RFB) == -EIO && !cfg.rfb_in_video);
	dma_error = 0;
	pwil_error = -EIO;
	CHECK(iris_mode_switch_proc(IRIS_MODE_PT2RFB) == -EIO);
	CHECK(cfg.pwil_mode == PT_MODE && !cfg.rfb_in_video && !iris_frc_cmd_payload);
	pwil_error = 0;
	CHECK(!iris_mode_switch_proc(IRIS_MODE_PT2RFB) && cfg.pwil_mode == RFB_MODE);
	for (i = 1; i <= 3; i++) {
		fail_alloc = i;
		CHECK(iris_mode_switch_proc(IRIS_MODE_FRC_PREPARE) == -ENOMEM);
		CHECK(!iris_frc_cmd_payload && !cfg.frc_setting_ready);
		CHECK(iris_mode_switch_proc(IRIS_MODE_RFB2FRC) == -EINVAL);
	}
	pairs = IRIS_FRC_CMD_PAYLOAD_LENGTH / 2 + 1;
	CHECK(iris_mode_switch_proc(IRIS_MODE_FRC_PREPARE) == -ENOSPC && !flushes);
	pairs = 128;
	fail_pkt = 1;
	CHECK(iris_mode_switch_proc(IRIS_MODE_FRC_PREPARE) == -ENOMEM && !flushes);
	fail_pkt = 0;
	flush_error = -ETIMEDOUT;
	CHECK(iris_ocp_write_mult_vals(960, words) == -ETIMEDOUT);
	CHECK(transfers == 18 && flushes == 1 && destroys == 1);
	CHECK(iris_mode_switch_proc(IRIS_MODE_FRC_PREPARE) == -ETIMEDOUT);
	CHECK(cfg.switch_mode == IRIS_MODE_PT2RFB && !cfg.frc_setting_ready);
	flush_error = 0;
	pkt.words = transfers = starts = stops = 0;
	CHECK(!iris_mode_switch_proc(IRIS_MODE_FRC_PREPARE));
	CHECK(pkt.words == 262 && transfers == 6 && starts == 1 && stops == 1);
	CHECK(!mspwil_par.frc_from_pt && cfg.frc_setting_ready);
	pwil_error = -EIO;
	CHECK(iris_mode_switch_proc(IRIS_MODE_RFB2FRC) == -EIO);
	CHECK(cfg.pwil_mode == RFB_MODE && !cfg.frc_setting_ready);
	pwil_error = 0;
	CHECK(!iris_mode_switch_proc(IRIS_MODE_FRC_PREPARE));
	CHECK(!iris_mode_switch_proc(IRIS_MODE_RFB2FRC) && cfg.pwil_mode == FRC_MODE);
	flush_error = -ETIMEDOUT;
	CHECK(iris_mode_switch_proc(IRIS_MODE_FRC_POST) == -ETIMEDOUT);
	CHECK(!cfg.mcu_running && !cfg.frc_setting_ready && cfg.pwil_mode == FRC_MODE);
	flush_error = 0;
	CHECK(!iris_mode_switch_proc(IRIS_MODE_FRC2RFB));
	CHECK(!iris_mode_switch_proc(IRIS_MODE_FRC_PREPARE));
	CHECK(!iris_mode_switch_proc(IRIS_MODE_RFB2FRC));
	CHECK(!iris_mode_switch_proc(IRIS_MODE_FRC_POST) && cfg.mcu_running);
	CHECK(!iris_mode_switch_proc(IRIS_MODE_FRC2RFB) && cfg.pwil_mode == RFB_MODE);
	flush_error = -ETIMEDOUT;
	CHECK(iris_mode_switch_proc(IRIS_MODE_RFB_POST) == -ETIMEDOUT);
	CHECK(cfg.mcu_running && !iris_frc_cmd_payload);
	flush_error = 0;
	CHECK(!iris_mode_switch_proc(IRIS_MODE_RFB_POST) && !cfg.mcu_running);
	pwil_error = -EIO;
	CHECK(iris_mode_switch_proc(IRIS_MODE_RFB2PT) == -EIO);
	CHECK(cfg.pwil_mode == RFB_MODE && cfg.rfb_in_video);
	pwil_error = 0;
	CHECK(!iris_mode_switch_proc(IRIS_MODE_RFB2PT) && cfg.pwil_mode == PT_MODE);
	CHECK(flushes == destroys);

	async_trial = true;
	flush_error = -EIO;
	CHECK(iris_ocp_write_mult_vals(2, words) == -EIO && !work_pending(&callback));
	flush_error = 0;
	for (i = 0; i < 256; i++) {
		reinit_completion(&gate);
		completion_status = completed_words = pkt.words = 0;
		ret = iris_mode_switch_proc(IRIS_MODE_FRC_PREPARE);
		complete(&gate);
		flush_work(&callback);
		CHECK(!ret && cfg.frc_setting_ready && completion_status == -ETIMEDOUT);
		CHECK(completed_words == 262 && flushes == destroys);
	}
	pr_info("IRIS PASS I2C partial, MCU/PWIL recovery, sync faults, PT-RFB-FRC, async late errors=256\n");
	return 0;
}
module_init(test_iris);
MODULE_DESCRIPTION("Iris video bypass and FRC fault injection");
MODULE_LICENSE("GPL");
