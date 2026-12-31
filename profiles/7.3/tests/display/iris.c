// SPDX-License-Identifier: GPL-2.0-only
/* Host-only API doubles for the Iris5 video mode timing. No device access. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef uint32_t u32;
typedef uint8_t u8;
typedef int64_t ktime_t;

#define BIT(n) (1U << (n))
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define IRIS_LOGI(...) print_none(__VA_ARGS__)
#define IRIS_LOGW(...) print_none(__VA_ARGS__)
#define IRIS_LOGE(...) print_none(__VA_ARGS__)
#define mutex_lock(m) assert((*(m))++ == 0)
#define mutex_unlock(m) assert(--(*(m)) == 0)
#define flush_work(w) do { } while (0)
#define ktime_get() 0
#define ktime_to_us(t) (t)
#define iris_dom_set(v) do { } while (0)

static void print_none(const char *fmt, ...) { }

enum { DSI_OP_VIDEO_MODE, DSI_OP_CMD_MODE };
enum { PASS_THROUGH_MODE, ANALOG_BYPASS_MODE, ABP_SLEEP_MODE };
enum { PT_MODE, RFB_MODE, FRC_MODE };
enum { SWITCH_ABYP_TO_ABYP, SWITCH_ABYP_TO_PT, SWITCH_PT_TO_ABYP, SWITCH_PT_TO_PT };
enum { IRIS_DTSI_NONE = 0xff, IRIS_IP_DTG = 5, PT_ABP_MASK = 3, PQ_SWITCH_MASK = 8 };

struct cmdq_pkt { int unused; };
struct mtk_ddp_comp { int unused; };
struct dsi_mode_info { u32 h_active, v_active, refresh_rate; };
struct iris_cmd_set { int unused; };
struct iris_cmd_desc { struct { const void *tx_buf; size_t tx_len; } msg; };
struct iris_ip_opt { struct iris_cmd_desc *cmd; };
struct iris_cfg {
	u8 rx_mode, tx_mode;
	int pwil_mode, i2c_preload_work;
	u32 panel_te, default_panel_te, ap_te, prev_sw_n2m;
	bool iris_i2c_switch;
	struct mtk_ddp_comp *mtk_comp;
	struct dsi_mode_info timing;
	struct { bool abyp_enable; } lp_ctrl;
	struct { u8 abypass_mode, pending_mode; int abypass_mutex; } abypss_ctrl;
	struct {
		int (*abyp_select)(int mode);
		bool (*abyp_enter)(int mode);
		bool (*abyp_exit)(int mode);
		void (*mipi_reset)(void);
		void (*pre_config_for_timing)(void);
	} abyp_ops;
};
struct iris_mtk_dsi_op {
	void (*transfer_vdo2cmd)(struct cmdq_pkt *, struct mtk_ddp_comp *, const void *, size_t, u32);
};

enum { VIA_NONE, VIA_CMDQ, VIA_I2C, VIA_DSI };

static struct iris_cfg cfg;
static struct mtk_ddp_comp comp;
static struct cmdq_pkt pkt;
static u8 *tm_cmd_map_arry;
static u32 new_tm_index, switch_case;
static volatile u32 cmd_list_index, cur_tm_index;
static unsigned int debug_lp_opt;
static u32 sent[32], sent_words, sent_via, fps, resets, enters, exits;

/* OCP header, address and DTG registers 0x00 to 0x38. */
static u32 payload[17] = { 0, 0, 1080, 120, 8, 28, 2436, 64, 4, 16, 0, 0, 0, 0, 40 };
static struct iris_cmd_desc dtg_cmd = { { payload, sizeof(payload) } };
static struct iris_ip_opt dtg_opt = { &dtg_cmd };

static struct iris_cfg *iris_get_cfg(void) { return &cfg; }
static bool iris_is_pt_mode(void) { return cfg.abypss_ctrl.abypass_mode == PASS_THROUGH_MODE; }
static int iris_lightup_opt_get(void) { return 0; }
static void iris_update_frc_fps(u8 rate) { fps = rate; }
static void iris_clean_frc_status(struct iris_cfg *pcfg) { }
static u32 gcd(u32 a, u32 b) { return b ? gcd(b, a % b) : a; }

static struct iris_ip_opt *iris_find_ip_opt(u8 ip, u8 opt)
{
	assert(ip == IRIS_IP_DTG && !opt);
	return &dtg_opt;
}

static void record(u32 via, const void *buf, size_t words)
{
	assert(!sent_via && words <= ARRAY_SIZE(sent));
	memcpy(sent, buf, words * sizeof(u32));
	sent_words = words;
	sent_via = via;
}

static void transfer(struct cmdq_pkt *handle, struct mtk_ddp_comp *c, const void *buf,
		     size_t len, u32 flags)
{
	assert(handle == &pkt && c == &comp && !flags);
	record(VIA_CMDQ, buf, len / 4);
}

static struct iris_mtk_dsi_op dsi_op = { transfer };
static struct iris_mtk_dsi_op *iris_get_mtk_dsi_op(void) { return &dsi_op; }

static int iris_i2c_single_conver_ocp_write(u32 *buf, u32 pairs)
{
	record(VIA_I2C, buf, pairs * 2);
	return 0;
}

static void iris_ocp_write_mult_vals(u32 words, u32 *buf) { record(VIA_DSI, buf, words); }
static u32 _iris_get_timing_index(const struct dsi_mode_info *t) { return 0; }
static bool _iris_support_timing_switch(void) { return false; }
static int iris_dsi_send_cmds(struct iris_cmd_set *cmds) { return 0; }

#include "iris.inc"

static int sel(int mode) { return mode; }
static bool enter(int mode)
{
	assert(cfg.abypss_ctrl.abypass_mutex);
	enters++;
	cfg.abypss_ctrl.abypass_mode = ANALOG_BYPASS_MODE;
	return false;
}

static bool leave(int mode)
{
	assert(cfg.abypss_ctrl.abypass_mutex);
	exits++;
	cfg.abypss_ctrl.abypass_mode = PASS_THROUGH_MODE;
	return true;
}

static void reset(void) { resets++; }

static void setup(int mode, u32 rate)
{
	cfg = (struct iris_cfg){
		.panel_te = rate, .ap_te = rate, .default_panel_te = 120,
		.mtk_comp = &comp, .iris_i2c_switch = true,
		.timing = { 1080, 2436, rate }, .lp_ctrl.abyp_enable = true,
		.abypss_ctrl.abypass_mode = mode,
		.abyp_ops = { sel, enter, leave, reset, reset },
	};
	sent_via = fps = resets = enters = exits = 0;
}

/* Reference output of the SP09 functions, recorded in an ARM64 emulator. */
struct dtg_ref {
	u8 via;
	u32 dflt, panel, ap, pwil, prev, words, out[19], next;
};
struct te_ref {
	u8 rx, tx, mode, pwil;
	u32 panel, ap, rate, new_panel, new_ap, dtg, fps;
};

#ifdef REFERENCE
#include REFERENCE
#else
static const struct dtg_ref dtg_refs[] = {
	{ 2, 120, 60, 60, 0, 0x0, 18, {
		0xf1200074, 0, 0xf1210000, 2, 0xf120001c, 2536,
		0xf1200030, 2560, 0xf1200048, 20, 0xf120004c, 5076,
		0xf1200050, 0x2794, 0xf120006c, 504, 0xf1210000, 2,
	}, 0x0 },
	{ 1, 120, 40, 40, 0, 0x0, 19, {
		0xfffffff4,
		0xf1200074, 0, 0xf1210000, 2, 0xf120001c, 5056,
		0xf1200030, 5080, 0xf1200048, 20, 0xf120004c, 7596,
		0xf1200050, 0x3b44, 0xf120006c, 756, 0xf1210000, 2,
	}, 0x0 },
	{ 1, 120, 120, 60, 1, 0x0, 19, {
		0xfffffff4,
		0xf1200074, 0x40020001, 0xf1210000, 3, 0xf120001c, 16,
		0xf1200030, 40, 0xf1200048, 20, 0xf120004c, 5076,
		0xf1200050, 0x2794, 0xf120006c, 252, 0xf1210000, 2,
	}, 0x40020001 },
	{ 1, 120, 120, 90, 1, 0x40020001, 19, {
		0xfffffff4,
		0xf1200074, 0x40040003, 0xf1210000, 2, 0xf120001c, 16,
		0xf1200030, 40, 0xf1200048, 20, 0xf120004c, 3396,
		0xf1200050, 6772, 0xf120006c, 252, 0xf1210000, 2,
	}, 0x40040003 },
	{ 3, 120, 120, 120, 1, 0x0, 18, {
		0xf1200074, 0, 0xf1210000, 2, 0xf120001c, 16,
		0xf1200030, 40, 0xf1200048, 20, 0xf120004c, 2556,
		0xf1200050, 5092, 0xf120006c, 252, 0xf1210000, 2,
	}, 0x0 },
};

static const struct te_ref te_refs[] = {
	{ 0, 0, 0, 0, 120, 120, 60, 60, 60, 1, 60 },
	{ 0, 0, 0, 0, 120, 120, 120, 120, 120, 0, 0 },
	{ 0, 0, 0, 1, 120, 120, 60, 120, 60, 1, 0 },
	{ 0, 0, 1, 0, 120, 120, 60, 60, 60, 0, 60 },
	{ 1, 1, 0, 0, 120, 120, 60, 60, 60, 0, 0 },
};
#endif

static void test_reference(void)
{
	for (size_t i = 0; i < ARRAY_SIZE(dtg_refs); i++) {
		const struct dtg_ref *r = &dtg_refs[i];

		setup(PASS_THROUGH_MODE, r->panel);
		cfg.default_panel_te = r->dflt;
		cfg.ap_te = r->ap;
		cfg.pwil_mode = r->pwil;
		cfg.prev_sw_n2m = r->prev;
		iris_dtg_setting_update(r->via == VIA_CMDQ ? &pkt : NULL, r->via == VIA_I2C);
		assert(sent_via == r->via && sent_words == r->words);
		assert(!memcmp(sent, r->out, r->words * sizeof(u32)));
		assert(cfg.prev_sw_n2m == r->next);
	}

	for (size_t i = 0; i < ARRAY_SIZE(te_refs); i++) {
		const struct te_ref *r = &te_refs[i];

		setup(r->mode, r->panel);
		cfg.rx_mode = r->rx;
		cfg.tx_mode = r->tx;
		cfg.pwil_mode = r->pwil;
		cfg.ap_te = r->ap;
		iris_update_panel_ap_te(&pkt, r->rate);
		assert(cfg.panel_te == r->new_panel && cfg.ap_te == r->new_ap);
		assert(sent_via == (r->dtg ? VIA_CMDQ : VIA_NONE) && fps == r->fps);
	}
}

static void switch_to(u32 rate)
{
	struct dsi_mode_info timing = { 1080, 2436, rate };

	switch_case = _iris_generate_switch_case(&timing);
	cfg.timing = timing;
	assert(!_iris_switch(&pkt, NULL, &timing));
}

static void test_switch(void)
{
	/* A rate change in pass-through reaches the DTG in the same packet. */
	setup(PASS_THROUGH_MODE, 120);
	switch_to(60);
	assert(sent_via == VIA_CMDQ && iris_is_pt_mode() && cfg.ap_te == 60);

	/* 144 Hz enters bypass and keeps the last supported rate. */
	setup(PASS_THROUGH_MODE, 120);
	switch_to(144);
	assert(enters == 1 && !iris_is_pt_mode() && !sent_via && cfg.ap_te == 120);
	assert(!iris_abypass_switch_proc(PASS_THROUGH_MODE, false, true) && !exits && !resets);

	switch_to(60);
	assert(!sent_via && cfg.ap_te == 60);
	assert(iris_abypass_switch_proc(PASS_THROUGH_MODE, false, true));
	assert(exits == 1 && resets == 2);

	/* A repeated request does not reset the running receiver. */
	assert(iris_abypass_switch_proc(PASS_THROUGH_MODE, false, true));
	assert(exits == 1 && resets == 2 && !cfg.abypss_ctrl.abypass_mutex);

	/* A truncated payload is not used. */
	dtg_cmd.msg.tx_len = 56;
	sent_via = VIA_NONE;
	iris_dtg_setting_update(NULL, true);
	assert(!sent_via);
}

int main(void)
{
	test_reference();
	test_switch();
	puts("iris: ok");
	return 0;
}
