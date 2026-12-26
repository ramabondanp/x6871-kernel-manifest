// SPDX-License-Identifier: GPL-2.0-only
/* Host adapter for SBE through selection of the next loading type. */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

typedef unsigned long long u64;
typedef int64_t s64;
#define READ_ONCE(x) (x)
#define max(a, b) ((a) > (b) ? (a) : (b))
#define clamp(v, lo, hi) ((v) < (lo) ? (lo) : (v) > (hi) ? (hi) : (v))
#define div64_u64(a, b) ((a) / (b))
#define IS_ERR_OR_NULL(p) ((uintptr_t)(p) == 0)
#define sbe_trace(...) ((void)0)
#define pr_debug(...) ((void)0)
#define NSEC_PER_SEC 1000000000ULL
#define sbe_get_time() (30 * NSEC_PER_SEC)
#define get_ux_list_length(head) (item_count)
#define list_for_each_entry(pos, head, member) \
	for (pos = items; pos < items + item_count; pos++)

struct ux_scroll_info {
	u64 start_ts, dur_ts, rescue_frame_time_count;
	int frame_list, frame_count, frame_cap_count, frame_ctime_count;
	int jank_count, rescue_count, rescue_cap_count, rescue_frame_count;
};

struct sbe_render_info {
	u64 target_time, sbe_rescue_target_time;
	int scroll_list, target_fps, loading_type, sbe_dy_enhance_f;
	int dy_compute_rescue, skip_loading, boost_loading, is_webfunctor;
};

static struct ux_scroll_info items[12];
static int item_count, scroll_cnt, sbe_loading_j_percent;
static int sbe_dy_rescue_enable = 1, sbe_enhance_f = 50;
static int sbe_loading_threashold_l = 18, sbe_loading_threashold_m = 30;
static int sbe_loading_threashold_h = 90;

#include "scroll.inc"

int main(void)
{
	struct sbe_render_info thr = {0};
	int recent, frames, jank, cap, cpu, rescue;
	u64 age, duration;

	while (scanf("%d%d%d%llu%llu%d%d%d%d%d%d%d%d%d%d%d%d",
		     &scroll_cnt, &item_count, &recent, &age, &duration, &thr.target_fps,
		     &sbe_loading_j_percent, &frames, &jank, &cap, &cpu, &rescue,
		     &thr.skip_loading, &thr.boost_loading, &thr.sbe_dy_enhance_f,
		     &sbe_dy_rescue_enable, &thr.dy_compute_rescue) == 17) {
		if (item_count < 0 || item_count > 12 || thr.target_fps <= 0)
			return 1;
		thr.target_time = NSEC_PER_SEC / thr.target_fps;
		thr.loading_type = -1;
		for (int i = 0; i < item_count; i++) {
			items[i] = (struct ux_scroll_info) {
				.start_ts = sbe_get_time() - (i < recent ? age : 15 * NSEC_PER_SEC),
				.dur_ts = duration,
				.frame_count = frames,
				.frame_cap_count = frames * (i ? 10 : cap),
				.frame_ctime_count = frames * (i ? 20 : cpu),
				.jank_count = i ? 0 : jank,
				.rescue_count = !i && rescue > 0,
				.rescue_frame_count = i ? 0 : rescue,
			};
		}
		sbe_calculate_dy_enhance(&thr);
		printf("%d\n", thr.loading_type);
	}
	return 0;
}
