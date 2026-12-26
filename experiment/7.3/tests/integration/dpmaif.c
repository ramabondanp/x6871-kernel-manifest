// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef uint64_t u64;
typedef uint32_t u32;

#define pr_info(...) ((void)0)
#define ARRAY_SIZE(a) (sizeof(a) / sizeof(*(a)))
#define IS_ERR_OR_NULL(p) (!(p) || (uintptr_t)(p) >= (uintptr_t)-4095)
#define apply_qos_cpu_freq() ((void)0)
#define apply_qos_isr() ((void)0)
#define apply_qos_rps() ((void)0)
#define update_tx_done_affinity() ((void)0)
#define apply_qos_task_affinity() ((void)0)

struct icc_path { u32 peak; };
struct device_node { u32 opp[2]; };
struct device { struct device_node *of_node; struct icc_path *path; };

static struct icc_path path;
static struct device_node node = { { 40800000, 35200000 } };
static int votes, lookups, reject;
static int s_curr_dl_idx, s_curr_ul_idx, s_dram_lvl;

#define s_dl_dvfs_tbl s_dl_dvfs_tbl_v5
#define s_ul_dvfs_tbl s_ul_dvfs_tbl_v5
#define s_dl_dvfs_items_num ARRAY_SIZE(s_dl_dvfs_tbl)
#define s_ul_dvfs_items_num ARRAY_SIZE(s_ul_dvfs_tbl)

static struct icc_path *of_icc_get(struct device *dev, const char *name)
{
	assert(!strcmp(name, "icc-mdspd-bw"));
	return dev->path;
}

static u32 dvfsrc_get_required_opp_peak_bw(struct device_node *np, int index)
{
	assert(np == &node && index >= 0 && index < 2);
	lookups++;
	return np->opp[index];
}

static int icc_set_bw(struct icc_path *p, u32 avg, u32 peak)
{
	assert(p == &path && !avg);
	votes++;
	if (reject)
		return -EIO;
	p->peak = peak;
	return 0;
}

#include "dpmaif.inc"

static void sample(u64 dl, u64 ul0, u64 ul1, int count, u32 peak)
{
	u64 up[] = {ul0, ul1};

	spd_qos_method(&dl, 1, up, ARRAY_SIZE(up));
	assert(votes == count && path.peak == peak);
}

int main(void)
{
	struct device dev = { .of_node = &node };

	qos_dram_init(&dev);
	mtk_ccci_qos_dram_update(1);
	dev.path = (struct icc_path *)(intptr_t)-ENODEV;
	qos_dram_init(&dev);
	mtk_ccci_qos_dram_update(1);
	dev.path = &path;
	dev.of_node = NULL;
	qos_dram_init(&dev);
	mtk_ccci_qos_dram_update(1);
	assert(!votes && !lookups);

	dev.of_node = &node;
	qos_dram_init(&dev);
	s_curr_dl_idx = s_dl_dvfs_items_num - 1;
	s_curr_ul_idx = s_ul_dvfs_items_num - 1;
	sample(0, 449999999, 0, 0, 0);
	sample(2000000000, 0, 0, 0, 0);
	sample(0, 300000000, 150000000, 1, 40800000);
	sample(1000000000, 450000001, 0, 1, 40800000);
	sample(0, 225000000, 0, 1, 40800000);
	sample(0, 224999999, 0, 2, 0);
	sample(0, 450000000, 0, 3, 40800000);
	sample(0, 0, 0, 4, 0);
	assert(lookups == 2);

	/* Exercise the alternate index separately from the MT6895 table. */
	mtk_ccci_qos_dram_update(0);
	mtk_ccci_qos_dram_update(0);
	mtk_ccci_qos_dram_update(2);
	assert(votes == 5 && path.peak == 35200000);
	reject = 1;
	mtk_ccci_qos_dram_update(1);
	assert(votes == 6 && path.peak == 35200000);
	reject = 0;
	node.opp[0] = 123456;
	mtk_ccci_qos_dram_update(1);
	assert(votes == 7 && path.peak == 123456);
	mtk_ccci_qos_dram_update(-1);
	assert(votes == 8 && !path.peak && lookups == 5);
	puts("PASS DPMAIF v5: uplink, downlink, histeresis, OPP dan galat ICC");
	return 0;
}
