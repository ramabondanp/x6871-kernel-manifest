// SPDX-License-Identifier: GPL-2.0-only
/* Host-only API doubles for the direct panel HBM path. No device access. */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

#define EXPORT_SYMBOL_GPL(x)
#define IS_ERR_OR_NULL(x) (!(x))
#define DDPMSG(...) (skips++)
#define DDPPR_ERR(...) (errors++)
#define DDP_MUTEX_LOCK(l, f, n) assert((*(l))++ == 0)
#define DDP_MUTEX_UNLOCK(l, f, n) assert(--(*(l)) == 0)
#define container_of(p, t, m) ((t *)((char *)(p) - offsetof(t, m)))
#define to_mtk_crtc(c) container_of(c, struct mtk_drm_crtc, base)
#define mtk_ddp_comp_get_type(id) (id)

enum { MTK_DSI, MTK_DP };
enum { CLIENT_CFG, CLIENT_DSI_CFG, CLIENT_NR };
enum { EVENT_STREAM_BLOCK, EVENT_CABC_EOF, EVENT_STREAM_DIRTY, EVENT_NR };
enum { DDP_FIRST_PATH };
enum { DSI_HBM_SET };

struct cmdq_client { int unused; };
struct cmdq_pkt { int unused; };
struct mtk_ddp_comp { int id; };
struct mtk_dsi { int pad; struct mtk_ddp_comp ddp_comp; bool output_en, doze_enabled; };
struct drm_crtc_state { bool active; };
struct drm_crtc { struct drm_crtc_state *state; };
struct mtk_drm_crtc {
	int lock;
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
	.gce_obj = { { &cfg, &dsi_cfg }, { 'B', 'E', 'D' } },
};
static struct drm_device dev = { &crtc0.base }, *drm_dev;
static struct mtk_ddp_comp *output = &panel.ddp_comp;
static struct cmdq_client *used;
static bool frame_mode, no_packet;
static int skips, errors, packets;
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

static int mtk_ddp_comp_io_cmd(struct mtk_ddp_comp *c, struct cmdq_pkt *p, int cmd, void *arg)
{
	assert(c == &panel.ddp_comp && p == &pkt && cmd == DSI_HBM_SET);
	step(*(bool *)arg ? '1' : '0');
	return 0;
}

#include "hbm.inc"

static const char *request(bool en)
{
	trace[0] = 0;
	mtkfb_set_panel_hbm(en);
	assert(!crtc0.lock && !packets);
	return trace;
}

int main(void)
{
	assert(!*request(true));
	drm_dev = &dev;

	/* Panel off, output off and doze ignore the request. */
	assert(!*request(true) && skips == 1);
	state.active = true;
	assert(!*request(true) && skips == 2);
	panel.output_en = panel.doze_enabled = true;
	assert(!*request(true) && skips == 3);
	panel.doze_enabled = false;

	/* Video mode uses the DSI client and leaves the frame events alone. */
	assert(!strcmp(request(true), "kw1f") && used == &dsi_cfg);
	assert(!strcmp(request(false), "kw0f"));

	frame_mode = true;
	assert(!strcmp(request(true), "kw-B?E-D1+E+Bf") && used == &cfg);
	frame_mode = false;

	no_packet = true;
	assert(!strcmp(request(true), "k") && errors == 1);
	no_packet = false;
	output = &(struct mtk_ddp_comp){ MTK_DP };
	assert(!*request(true));
	output = NULL;
	assert(!*request(true) && skips == 3);
	puts("Jalur HBM panel lulus");
	return 0;
}
