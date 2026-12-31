// SPDX-License-Identifier: GPL-2.0-only
/* Host-only API doubles for the direct panel HBM path. No device access. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

#define EXPORT_SYMBOL_GPL(x)
#define IS_ERR_OR_NULL(x) (!(x))
#define DDPMSG(...) (msgs++)
#define DDPINFO(...) do { } while (0)
#define CRTC_MMP_MARK(...) do { } while (0)
#define IS_ERR(x) 0
#define PTR_ERR(x) 0
#define atomic_read(v) (*(v))
#define msecs_to_jiffies(ms) (ms)
#define time_before(a, b) ((long)((a) - (b)) < 0)
#define wait_event_interruptible(wq, cond) (step('m'), mode_switch = 0, assert(cond))
#define mode_switch crtc0.singal_for_mode_switch
#define DDPPR_ERR(...) (errors++)
#define DDP_MUTEX_LOCK(l, f, n) assert((*(l))++ == 0)
#define DDP_MUTEX_UNLOCK(l, f, n) assert(--(*(l)) == 0)
#define container_of(p, t, m) ((t *)((char *)(p) - offsetof(t, m)))
#define to_mtk_crtc(c) container_of(c, struct mtk_drm_crtc, base)
#define mtk_ddp_comp_get_type(id) (id)

enum { MTK_DSI, MTK_DP };
enum { CLIENT_CFG, CLIENT_DSI_CFG, CLIENT_NR };
enum { EVENT_STREAM_BLOCK, EVENT_CABC_EOF, EVENT_NR };
enum { DDP_FIRST_PATH };
enum { DSI_HBM_SET, DSI_HBM_GET_STATE };
enum { MTK_DISP_EVENT_BLANK, TRAN_DISP_BLANK_NOTIFY_FINGERPRINT };

struct cmdq_client { int unused; };
struct cmdq_pkt { int unused; };
struct mtk_ddp_comp;
struct mtk_ddp_comp_funcs { int (*io_cmd)(struct mtk_ddp_comp *, struct cmdq_pkt *, int, void *); };
struct mtk_ddp_comp { int id; const struct mtk_ddp_comp_funcs *funcs; };
struct mtk_dsi { int pad; struct mtk_ddp_comp ddp_comp; bool output_en, doze_enabled, panel_hbm_hold;
	unsigned long panel_hbm_expires; };
struct drm_crtc_state { bool active; };
struct drm_crtc { struct drm_crtc_state *state; };
struct mtk_drm_crtc {
	int lock, singal_for_mode_switch, mode_switch_end_wq;
	bool enabled;
	struct drm_crtc base;
	struct { struct cmdq_client *client[CLIENT_NR]; int event[EVENT_NR]; } gce_obj;
};
struct drm_device { struct drm_crtc *crtc; };

static struct cmdq_client cfg, dsi_cfg;
static struct cmdq_pkt pkt;
static struct drm_crtc_state state;
static struct mtk_dsi panel = { .ddp_comp.id = MTK_DSI };
static struct mtk_drm_crtc crtc0 = {
	.base.state = &state,
	.gce_obj = { { &cfg, &dsi_cfg }, { 'B', 'E' } },
};
static struct drm_device dev = { &crtc0.base }, *drm_dev;
static struct mtk_ddp_comp *output = &panel.ddp_comp;
static struct cmdq_client *used;
static bool frame_mode, no_packet, panel_hbm;
static int msgs, errors, packets, notified;
static unsigned long jiffies = 100;
static char trace[32];

static void step(int c)
{
	size_t n = strlen(trace);

	assert(crtc0.lock == 1 && n + 1 < sizeof(trace));
	trace[n] = c;
	trace[n + 1] = 0;
}

static struct drm_crtc *drm_crtc_from_index(struct drm_device *d, int i)
{
	assert(!i);
	return d->crtc;
}

static struct mtk_ddp_comp *mtk_ddp_comp_request_output(struct mtk_drm_crtc *c)
{
	return output;
}

static bool mtk_crtc_is_frame_trigger_mode(struct drm_crtc *c)
{
	return frame_mode;
}

static void mtk_drm_idlemgr_kick(const char *f, struct drm_crtc *c, int lock)
{
	assert(!lock);
	step('k');
}

static struct cmdq_pkt *cmdq_pkt_create(struct cmdq_client *c)
{
	used = c;
	packets += !no_packet;
	return no_packet ? NULL : &pkt;
}

static void mtk_crtc_wait_frame_done(struct mtk_drm_crtc *c, struct cmdq_pkt *p, int path, int clear)
{
	assert(!clear);
	step('w');
}

static void cmdq_pkt_clear_event(struct cmdq_pkt *p, int e) { step('-'); step(e); }
static void cmdq_pkt_wfe(struct cmdq_pkt *p, int e) { step('?'); step(e); }
static void cmdq_pkt_set_event(struct cmdq_pkt *p, int e) { step('+'); step(e); }
static void cmdq_pkt_flush(struct cmdq_pkt *p) { step('f'); }
static void cmdq_pkt_destroy(struct cmdq_pkt *p) { packets--; }

static int io_cmd(struct mtk_ddp_comp *c, struct cmdq_pkt *p, int cmd, void *arg)
{
	if (cmd == DSI_HBM_GET_STATE) {
		*(bool *)arg = panel_hbm;
		return 0;
	}
	assert(c == &panel.ddp_comp && p == &pkt && cmd == DSI_HBM_SET);
	panel_hbm = *(bool *)arg;
	step(panel_hbm ? '1' : '0');
	return 0;
}

static const struct mtk_ddp_comp_funcs funcs = { io_cmd };

static void mtk_disp_notifier_call_chain(int event, int *blank)
{
	notified++;
}

#include "hbm.inc"

static const char *request(bool en)
{
	trace[0] = 0;
	mtkfb_set_panel_hbm(en);
	assert(!crtc0.lock && !packets);
	return trace;
}

/* An atomic flush that carries the given HBM_ENABLE property. */
static const char *frame(bool en)
{
	trace[0] = 0;
	crtc0.lock = 1;
	mtk_drm_crtc_set_panel_hbm(&crtc0.base, en);
	crtc0.lock = 0;
	assert(!packets);
	return trace;
}

int main(void)
{
	assert(!*request(true));
	drm_dev = &dev;
	panel.ddp_comp.funcs = &funcs;

	/* Panel off, output off, doze and a stopped CRTC ignore the request. */
	assert(!*request(true) && msgs == 1);
	state.active = true;
	assert(!*request(true) && msgs == 2);
	panel.output_en = panel.doze_enabled = true;
	assert(!*request(true) && msgs == 3);
	panel.doze_enabled = false;
	assert(!*request(true) && errors == 1 && !panel.panel_hbm_hold);
	crtc0.enabled = true;

	/* Writing 0 at boot sends nothing. */
	assert(!*request(false) && !*frame(false));

	/* Frames without HBM_ENABLE keep HBM on until userspace writes 0. */
	assert(!strcmp(request(true), "kw-B?E1+E+Bf") && used == &dsi_cfg);
	assert(!*frame(false) && !*frame(true) && !notified);
	assert(!strcmp(request(false), "kw-B?E0+E+Bf") && !*frame(false));

	/* A pending mode switch finishes first. */
	mode_switch = 1;
	assert(!strcmp(request(true), "kmw-B?E1+E+Bf"));

	/* A lost 0 ends with the first frame after the limit. */
	jiffies += PANEL_HBM_HOLD_MS - 1;
	assert(!*frame(false));
	jiffies++;
	assert(!strcmp(frame(false), "kw-B?E0+E+Bf") && !panel_hbm);
	request(false);

	/* The compositor path is unchanged while the node is idle. */
	assert(!strcmp(frame(true), "kw-B?E1+E+Bf") && notified == 1);
	assert(!strcmp(frame(false), "kw-B?E0+E+Bf") && notified == 1);

	/* Doze ends HBM on its next frame, and writing 0 there drops the hold. */
	request(true);
	panel.doze_enabled = true;
	assert(*frame(false) && !panel_hbm);
	assert(!*request(false) && !panel.panel_hbm_hold);
	panel.doze_enabled = false;

	frame_mode = true;
	assert(*request(true) && used == &cfg);
	assert(*request(false));
	frame_mode = false;

	no_packet = true;
	assert(!strcmp(request(true), "k") && !panel.panel_hbm_hold);
	no_packet = false;
	output = &(struct mtk_ddp_comp){ .id = MTK_DP };
	assert(!mtk_dsi_panel_hbm_held(output) && !*request(true));
	output = NULL;
	assert(!*request(true) && !*frame(false));
	puts("Jalur HBM panel lulus");
	return 0;
}
