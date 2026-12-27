// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the DRM v1 gamma helpers with a recording CMDQ. */
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>

#define BIT(n) (1U << (n))
#define GAMMA_RESUME 1

struct mtk_disp_gamma_primary {
	unsigned int table_config_sel, table_out_sel;
	bool need_refinalize;
};

struct mtk_disp_gamma {
	struct mtk_disp_gamma_primary *primary_data;
	struct mtk_ddp_comp *companion;
	bool is_right_pipe;
};

struct mtk_drm_crtc {
	bool is_dual_pipe;
};

struct mtk_ddp_comp {
	struct mtk_drm_crtc *mtk_crtc;
	struct mtk_disp_gamma gamma;
	unsigned int regs_pa, cmdq_base;
};

#define comp_to_gamma(comp) (&(comp)->gamma)

struct cmdq_pkt {
	unsigned int count;
	unsigned int addresses[4];
};

static struct cmdq_pkt packet;
static unsigned int selector;
static struct mtk_ddp_comp *flushed;

static void disp_gamma_flush_sram(struct mtk_ddp_comp *comp, int mode)
{
	assert(mode == GAMMA_RESUME && !flushed && !packet.count);
	flushed = comp;
}

static void cmdq_pkt_write(struct cmdq_pkt *pkt, unsigned int base,
			   unsigned int addr, unsigned int value, unsigned int mask)
{
	assert(pkt == &packet && pkt->count < 4);
	assert(addr >= base && addr - base < 0x100);
	if (addr - base == 0x14)
		assert(mask == 3 && value == selector);
	else
		assert(addr - base == 0x20 && mask == 2 && value == 2);
	pkt->addresses[pkt->count++] = addr;
}

#include "gamma.inc"

static void check(unsigned int count, unsigned int *expected)
{
	assert(packet.count == count);
	for (unsigned int i = 0; i < count; i++)
		assert(packet.addresses[i] == expected[i]);
	packet.count = 0;
}

int main(void)
{
	struct mtk_disp_gamma_primary data = { 0 };
	struct mtk_drm_crtc crtc = { .is_dual_pipe = true };
	struct mtk_ddp_comp left = { &crtc, { &data, NULL, false }, 0, 0 };
	struct mtk_ddp_comp right = { &crtc, { &data, &left, true }, 0x100, 0x100 };

	left.gamma.companion = &right;
	for (unsigned int i = 0; i < 4; i++) {
		selector = i;
		data.table_config_sel = i >> 1;
		data.table_out_sel = i & 1;
		disp_gamma_apply_lut(&left, &packet);
		check(4, (unsigned int[]){ 0x14, 0x114, 0x20, 0x120 });
	}

	data.need_refinalize = true;
	disp_gamma_restore_lut(&left, &packet);
	check(1, (unsigned int[]){ 0x20 });
	assert(!flushed && data.need_refinalize);
	disp_gamma_restore_lut(&right, &packet);
	check(3, (unsigned int[]){ 0x14, 0x114, 0x120 });
	assert(flushed == &right && !data.need_refinalize);
	flushed = NULL;
	disp_gamma_restore_lut(&right, &packet);
	check(3, (unsigned int[]){ 0x14, 0x114, 0x120 });
	assert(!flushed);

	/* Ignore stale companions in single-pipe mode. */
	crtc.is_dual_pipe = false;
	disp_gamma_apply_lut(&left, &packet);
	check(2, (unsigned int[]){ 0x14, 0x20 });
	data.need_refinalize = true;
	disp_gamma_restore_lut(&left, &packet);
	check(2, (unsigned int[]){ 0x14, 0x20 });
	assert(flushed == &left && !data.need_refinalize);

	crtc.is_dual_pipe = true;
	right.gamma.companion = NULL;
	disp_gamma_restore_lut(&right, &packet);
	check(2, (unsigned int[]){ 0x114, 0x120 });
	puts("PASS: DRM v1 gamma SRAM selection, LUT enable and resume");
	return 0;
}
