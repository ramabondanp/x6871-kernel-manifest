// SPDX-License-Identifier: GPL-2.0-only
/* Host-only API doubles for the panel HBM request. No device access. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>

#define EXPORT_SYMBOL_GPL(x)
#define IS_ERR_OR_NULL(x) (!(x))
#define lockdep_assert_held(l) assert(*(l) == 1)
#define DDP_MUTEX_LOCK(l, f, n) assert((*(l))++ == 0)
#define DDP_MUTEX_UNLOCK(l, f, n) assert(--(*(l)) == 0)
#define to_mtk_crtc(c) ((struct mtk_drm_crtc *)(c))
#define to_mtk_crtc_state(s) ((struct mtk_crtc_state *)(s))

enum { CRTC_PROP_HBM_ENABLE, CRTC_PROP_NUM };
struct drm_crtc_state { int unused; };
struct mtk_crtc_state { struct drm_crtc_state base; unsigned long prop_val[CRTC_PROP_NUM]; };
struct drm_crtc { struct drm_crtc_state *state; };
struct mtk_drm_crtc { struct drm_crtc base; bool enabled, panel_hbm_req; int lock; };
struct drm_device { struct drm_crtc *crtc; };

static struct mtk_crtc_state states[2];
static struct mtk_drm_crtc crtcs[2] = {
	{ .base.state = &states[0].base }, { .base.state = &states[1].base },
};
static struct drm_device dev = { &crtcs[0].base }, *drm_dev;
static bool panel_hbm;
static int fail, sets;

static struct drm_crtc *drm_crtc_from_index(struct drm_device *d, int i)
{
	assert(!i);
	return d->crtc;
}

int mtk_drm_crtc_set_panel_hbm(struct drm_crtc *crtc, bool en)
{
	assert(to_mtk_crtc(crtc)->lock == 1 && crtc == &crtcs[0].base);
	if (panel_hbm == en)
		return 0;
	if (!to_mtk_crtc(crtc)->enabled)
		return -EINVAL;
	if (fail)
		return fail;
	panel_hbm = en;
	sets++;
	return 0;
}

int mtk_drm_crtc_hbm_wait(struct drm_crtc *crtc, bool en)
{
	assert(to_mtk_crtc(crtc)->lock == 1);
	return 0;
}

#include "hbm.inc"

/* The generator checks that atomic_flush applies this same value. */
static void frame(void)
{
	crtcs[0].lock = 1;
	mtk_drm_crtc_set_panel_hbm(&crtcs[0].base,
				   mtk_drm_crtc_panel_hbm_wanted(&crtcs[0]));
	crtcs[0].lock = 0;
}

int main(void)
{
	unsigned long *prop = &states[0].prop_val[CRTC_PROP_HBM_ENABLE];

	assert(mtkfb_set_panel_hbm(true) == -ENODEV);
	drm_dev = &dev;

	/* A sleeping panel refuses HBM and keeps no stale request. */
	assert(mtkfb_set_panel_hbm(true) == -EINVAL && !crtcs[0].panel_hbm_req);
	assert(!mtkfb_set_panel_hbm(false));
	crtcs[0].enabled = true;
	frame();
	assert(!panel_hbm && !sets);

	/* The request survives frames that do not carry the property. */
	assert(!mtkfb_set_panel_hbm(true) && panel_hbm);
	frame();
	frame();
	assert(panel_hbm && sets == 1);
	assert(!mtkfb_set_panel_hbm(false) && !panel_hbm);
	frame();
	assert(!panel_hbm && sets == 2);

	/* Releasing the node does not cancel HBM owned by the compositor. */
	*prop = 1;
	frame();
	assert(!mtkfb_set_panel_hbm(true) && !mtkfb_set_panel_hbm(false));
	assert(panel_hbm);
	*prop = 0;
	frame();
	assert(!panel_hbm);

	/* Another CRTC never inherits the request. */
	assert(!mtkfb_set_panel_hbm(true));
	crtcs[1].lock = 1;
	assert(!mtk_drm_crtc_panel_hbm_wanted(&crtcs[1]));
	crtcs[1].lock = 0;

	/* Screen off drops it, so the next resume is not in HBM. */
	crtcs[0].lock = 1;
	hbm_crtc_off(&crtcs[0]);
	crtcs[0].lock = 0;
	panel_hbm = false;
	crtcs[0].enabled = true;
	frame();
	assert(!panel_hbm);

	fail = -ENOMEM;
	assert(mtkfb_set_panel_hbm(true) == -ENOMEM && !crtcs[0].panel_hbm_req);
	fail = 0;
	frame();
	assert(!panel_hbm);
	puts("Permintaan HBM panel lulus");
	return 0;
}
