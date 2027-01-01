// SPDX-License-Identifier: GPL-2.0-only
/* Host-only CMDQ doubles for the Iris5 command sender. No device access. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint32_t u32;

#define DDPINFO(...) do { } while (0)
#define DDPPR_ERR(...) do { } while (0)
#define IS_ERR_OR_NULL(p) (!(p))
#define PTR_ERR(p) ((int)(intptr_t)(p))
#define to_mtk_crtc(c) ((struct mtk_drm_crtc *)(c))
#define max_t(t, a, b) ((t)(a) > (t)(b) ? (t)(a) : (t)(b))

enum { CLIENT_CFG, CLIENT_DSI_CFG, CLIENT_MAX };
enum { EVENT_CMD_EOF, EVENT_STREAM_EOF, EVENT_CABC_EOF, EVENT_STREAM_BLOCK, EVENT_MAX };
enum { DSI_STOP_VDO_MODE, DSI_START_VDO_MODE, COMP_REG_START };
enum { DDP_FIRST_PATH, DDP_SECOND_PATH };

struct cmdq_client { int id; };
struct cmdq_pkt { struct cmdq_client *cl; char ops[128]; bool done; };
struct drm_crtc { int unused; };
struct mtk_panel_ext { void *params; };
struct mtk_drm_crtc {
	struct drm_crtc base;
	bool enabled;
	int ddp_mode, *mutex[1];
	struct mtk_panel_ext *panel_ext;
	struct { struct cmdq_client *client[CLIENT_MAX]; int event[EVENT_MAX]; } gce_obj;
};
struct mtk_ddp_comp { struct mtk_drm_crtc *mtk_crtc; };
struct iris_cmd_desc { struct { const void *tx_buf; size_t tx_len; } msg; };
struct iris_cmd_set { int state, count; struct iris_cmd_desc *cmds; };
struct iris_cfg { struct drm_crtc *crtc; struct mtk_ddp_comp *mtk_comp; u32 split_pkt_size; };
struct iris_mtk_dsi_op {
	void (*transfer)(struct mtk_ddp_comp *, void *, void *, unsigned int, int);
	void (*transfer_vdo2cmd)(struct cmdq_pkt *, struct mtk_ddp_comp *, const void *, size_t, u32);
};

static struct cmdq_client clients[CLIENT_MAX] = { { CLIENT_CFG }, { CLIENT_DSI_CFG } };
static struct mtk_drm_crtc crtc;
static struct mtk_ddp_comp comp = { &crtc };
static struct iris_cfg cfg = { &crtc.base, &comp, 1 };
static bool frame_mode, g_mobile_log;
static int alive, waits, submit_err;
static char sent[512];

static struct iris_cfg *iris_get_cfg(void) { return &cfg; }
static void mtk_drm_idlemgr_kick(const char *s, struct drm_crtc *c, int l) { }
static bool mtk_crtc_is_frame_trigger_mode(struct drm_crtc *c) { return frame_mode; }
static bool mtk_crtc_with_sub_path(struct drm_crtc *c, int mode) { return false; }
static bool mtk_crtc_is_connector_enable(struct mtk_drm_crtc *c) { return true; }
static void mtk_drm_crtc_analysis(struct drm_crtc *c) { }
static void mtk_drm_crtc_dump(struct drm_crtc *c) { }

static void op(struct cmdq_pkt *pkt, const char *name)
{
	assert(!pkt->done && strlen(pkt->ops) + 2 < sizeof(pkt->ops));
	strcat(pkt->ops, name);
}

static struct cmdq_pkt *cmdq_pkt_create(struct cmdq_client *cl)
{
	struct cmdq_pkt *pkt = calloc(1, sizeof(*pkt));

	assert(pkt && cl);
	pkt->cl = cl;
	alive++;
	return pkt;
}

static void cmdq_pkt_destroy(struct cmdq_pkt *pkt)
{
	assert(pkt->done && alive-- > 0);
	free(pkt);
}

static void submit(struct cmdq_pkt *pkt)
{
	char text[160];

	snprintf(text, sizeof(text), "%d:%s ", pkt->cl->id, pkt->ops);
	strcat(sent, text);
}

static int cmdq_pkt_flush(struct cmdq_pkt *pkt)
{
	pkt->done = true;
	if (submit_err)
		return submit_err;
	submit(pkt);
	waits++;
	return 0;
}

static void cmdq_pkt_wfe(struct cmdq_pkt *pkt, int event)
{
	assert(event == EVENT_CMD_EOF);
	op(pkt, "W");
}
static void cmdq_pkt_clear_event(struct cmdq_pkt *pkt, int event)
{
	assert(event == EVENT_CMD_EOF);
	op(pkt, "C");
}
static void cmdq_pkt_set_event(struct cmdq_pkt *pkt, int event) { op(pkt, "E"); }
static void mtk_crtc_wait_frame_done(struct mtk_drm_crtc *c, struct cmdq_pkt *pkt, int path, int clr)
{
	op(pkt, "w");
}
static void mtk_disp_mutex_trigger(int *mutex, struct cmdq_pkt *pkt) { op(pkt, "M"); }
static void mtk_ddp_comp_io_cmd(struct mtk_ddp_comp *c, struct cmdq_pkt *pkt, int cmd, void *arg)
{
	op(pkt, cmd == DSI_STOP_VDO_MODE ? "[" : cmd == DSI_START_VDO_MODE ? "]" : "S");
}
static void transfer(struct mtk_ddp_comp *c, void *pkt, void *buf, unsigned int len, int state)
{
	op(pkt, buf);
}
static void transfer_vdo2cmd(struct cmdq_pkt *pkt, struct mtk_ddp_comp *c, const void *buf,
			     size_t len, u32 flags)
{
	op(pkt, buf);
}
static struct iris_mtk_dsi_op dsi_op = { transfer, transfer_vdo2cmd };
static struct iris_mtk_dsi_op *iris_get_mtk_dsi_op(void) { return &dsi_op; }

#include "iris-send.inc"

int main(void)
{
	struct iris_cmd_desc cmds[] = { { { "a", 1000 } }, { { "b", 1000 } }, { { "c", 1000 } } };
	struct iris_cmd_set set = { 0, 3, cmds };
	int fails = 0;

#define CHECK(name, cond) do { \
	if (!(cond)) { \
		fails++; \
		printf("iris-send: GAGAL %s: %s waits=%d\n", name, sent, waits); \
	} \
	sent[0] = 0; \
	waits = 0; \
} while (0)

	crtc.enabled = true;
	crtc.gce_obj.client[CLIENT_CFG] = &clients[CLIENT_CFG];
	crtc.gce_obj.client[CLIENT_DSI_CFG] = &clients[CLIENT_DSI_CFG];
	for (int i = 0; i < EVENT_MAX; i++)
		crtc.gce_obj.event[i] = i;
	/* SP09 iris_send_cmdq_cmds(): 3840 / (split + 8) commands per packet. */
	cfg.split_pkt_size = 1912;

	/*
	 * Video mode uses the DSI queue and waits for one frame end per packet.
	 * SP09 does not wait for completion here. This driver does, so that a
	 * timeout reaches the mode switch code.
	 */
	assert(!iris_send_cmdq_cmds(&set, 0, NULL));
	CHECK("mode video", waits == 2 && !strcmp(sent, "1:W[abC]MS 1:W[cC]MS "));
	assert(!alive);

	submit_err = -ETIMEDOUT;
	assert(iris_send_cmdq_cmds(&set, 0, NULL) == -ETIMEDOUT);
	assert(!alive);
	submit_err = 0;

	/* Without a DSI queue the sender falls back to the configuration queue. */
	crtc.gce_obj.client[CLIENT_DSI_CFG] = NULL;
	assert(!iris_send_cmdq_cmds(&set, 0, NULL));
	CHECK("tanpa kanal DSI", !strncmp(sent, "0:", 2));
	crtc.gce_obj.client[CLIENT_DSI_CFG] = &clients[CLIENT_DSI_CFG];

	/* Command mode keeps waiting on the configuration queue. */
	frame_mode = true;
	assert(!iris_send_cmdq_cmds(&set, 0, NULL));
	CHECK("mode command", waits == 2 && !strcmp(sent, "0:wab 0:wc "));
	assert(!alive);

	crtc.enabled = false;
	assert(iris_send_cmdq_cmds(&set, 0, NULL) == -EINVAL && !alive);
	if (!fails)
		puts("iris-send: ok");
	return !!fails;
}
