// SPDX-License-Identifier: GPL-2.0-only
/* Run the SBE policy helpers with recorded core control callbacks. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

typedef int64_t s64;
#define READ_ONCE(x) (x)
#define clamp(v, lo, hi) ((v) < (lo) ? (lo) : (v) > (hi) ? (hi) : (v))
#define div_s64(a, b) ((a) / (b))
#define sbe_trace(...) ((void)0)
#define UX 3

struct sbe_render_info {
	int target_fps, peak_frame_count, loading_type;
	bool skip_loading;
};

static int policy, demand[3], vip = 1;
static int sbe_ignore_vip_task_enable = 1, sbe_ignore_vip_task_status;

static int core_ctl_get_policy(void)
{
	return policy;
}

static void core_ctl_set_min_cpus(int cluster, int count, int requester, int enable)
{
	assert(cluster == 1 || cluster == 2);
	assert(requester == UX && enable == !!count);
	demand[cluster] = count;
}

static void core_ctl_consider_VIP(int enable)
{
	vip = enable;
}

#include "sbe.inc"

int main(void)
{
	struct sbe_render_info thr = { 0 };
	const int fps[] = { 30, 60, 90, 120, 144 };
	const int pct[] = { 0, 1, 10, 20, 50, 100 };

	assert(SBE_BOOST_LOADING == 16 && SBE_SKIP_LOADING == 17);
	assert(sbe_loading_j_percent == 20 && sbe_core_ctl_enable == 1);
	for (int i = 0; i < sizeof(fps) / sizeof(*fps); i++)
		for (int j = 0; j < sizeof(pct) / sizeof(*pct); j++)
			for (int n = 0; n <= fps[i] + 1; n++)
				for (int mask = 0; mask < 4; mask++) {
					thr.target_fps = fps[i];
					thr.loading_type = mask & 1 ? RENDER_LOADING_PEAK : 0;
					thr.skip_loading = mask >> 1;
					thr.peak_frame_count = n;
					sbe_loading_j_percent = pct[j];
					bool peak = sbe_peak_reached(&thr);

					assert(peak == (!mask && n >= fps[i] * pct[j] / 100));
					printf("%d %d %d %d %d %d\n", fps[i], pct[j], n,
					       mask & 1, mask >> 1, peak);
				}

	sbe_request_cores(SBE_PREFER_NONE, true);
	assert(!demand[1] && !demand[2]);
	policy = 1;
	sbe_request_cores(SBE_PREFER_M, true);
	assert(demand[1] == 3 && !demand[2]);
	sbe_request_cores(SBE_PREFER_BIG, true);
	assert(demand[1] == 3 && demand[2] == 1);
	sbe_core_ctl_ignore_vip_task(&thr, 1);
	assert(!vip);
	sbe_core_ctl_enable = 0;
	sbe_core_ctl_ignore_vip_task(&thr, 1);
	assert(vip);
	sbe_request_cores(SBE_PREFER_NONE, false);
	sbe_request_cores(SBE_PREFER_NONE, true);
	assert(!demand[1] && !demand[2]);
	return 0;
}
