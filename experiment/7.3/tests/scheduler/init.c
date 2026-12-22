// SPDX-License-Identifier: GPL-2.0-only
/* Host-only API doubles. Each case starts with a fresh module image. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define __init
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define IS_ENABLED(x) 1
#define mutex_lock(x) ((void)0)
#define mutex_unlock(x) ((void)0)
#define smp_store_release(p, v) (*(p) = (v))
#define WRITE_ONCE(p, v) ((p) = (v))
#define rcu_assign_pointer(p, v) WRITE_ONCE(p, v)
#define static_key_enabled(p) (*(p))
#define static_branch_enable(p) (*(p) = true)
#define tracepoint_update_call(tp, f) assert((tp)->funcs[0].func)
#define str_has_prefix(s, p) (!strncmp(s, p, strlen(p)))
#define ANDROID_RVH_NR_PROBES_MAX 2
#define TURBO_RVH(n) { &TP_##n, &turbo_ready }

struct tracepoint_func { void *func; };
struct tracepoint {
	const char *name;
	struct tracepoint_func *funcs;
	struct extension { void *regfunc; } *ext;
	bool key;
};
struct android_rvh_probe { struct tracepoint *tp; void *probe; };
static struct tracepoint points[6];
static int step, fail, depth, allocated;
static bool vip_defaults;
static bool turbo_ready, vip_ready, synced, need_sync;
static const char *stack[16];
static int *cur_wall_time, *prev_wall_time, *cur_idle_time, *prev_idle_time;
static int max_cpus;
static struct { int *cpu_loading; } ci;
static void *uclamp_wq, *domains;

static void *allocate(size_t n, size_t size)
{
	if (++step == fail)
		return NULL;
	allocated++;
	return calloc(n, size);
}

static void kfree(void *p)
{
	if (p) {
		assert(--allocated >= 0);
		free(p);
	}
}

static int get(const char *resource)
{
	assert(!vip_ready && !turbo_ready);
	if (++step == fail)
		return -ENOMEM;
	stack[depth++] = resource;
	if (strchr(resource, ':'))
		need_sync = true;
	return 0;
}

static void put(const char *resource)
{
	assert(depth && !strcmp(stack[--depth], resource));
	if (!strcmp(resource, "driver") && need_sync)
		assert(synced);
}

#define kcalloc(n, size, flags) allocate(n, size)
#define rvh_zalloc_funcs(n) allocate(n, sizeof(struct tracepoint_func))
#define num_possible_cpus() 8
#define init_hmp_domains() ((domains = allocate(1, 1)) ? 0 : -ENOMEM)
#define init_top_app_css() ((void)0)
#define create_singlethread_workqueue(name) allocate(1, 1)
#define destroy_workqueue(p) kfree(p)
#define platform_driver_register(p) get("driver")
#define platform_driver_unregister(p) put("driver")
#define register_cgroup_attach_tp() get("cgroup:attach")
#define unregister_cgroup_attach_tp() put("cgroup:attach")
#define init_vip_default_hooks() (vip_defaults = true)
#define init_tt_input_handler() get("input")
#define input_unregister_handler(p) put("input")
#define register_trace_android_rvh_prepare_prio_fork(fn, data) (-get("fork"))
#define synchronize_srcu(p) (synced = true)

#include "init.inc"

int main(int argc, char **argv)
{
	struct tracepoint_func existing[3] = { { &step }, { &depth } };
	bool busy = !strcmp(argv[1], "busy");
	bool shared = !strcmp(argv[1], "shared");
	bool vip = !strcmp(argv[1], "vip");
	int slot = atoi(argv[2]);
	int ret;

	for (int i = 0; i < 6; i++)
		points[i].name = "android_rvh_mock";
	if (busy || shared) {
		points[slot].key = true;
		points[slot].funcs = existing;
		if (shared)
			existing[1].func = NULL;
	} else {
		fail = slot;
	}

	ret = vip ? init_vip_engine() : init_task_turbo();
	assert(vip_defaults == (vip && !ret));
	if (fail || busy) {
		assert(ret == (busy ? -EBUSY : -ENOMEM));
		assert(!allocated && !depth && (!need_sync || synced));
		assert(!PUBLISHED && !turbo_ready && !vip_ready);
		for (int i = 0; i < 6; i++) {
			assert(points[i].key == (busy && i == slot));
			assert(points[i].funcs == (busy && i == slot ? existing : NULL));
		}
		assert(existing[0].func == &step && existing[1].func == &depth);
	} else {
		assert(!ret && PUBLISHED && vip_ready == vip && turbo_ready != vip);
		assert(depth == (vip ? 6 : 11));
		assert(step == (vip ? 12 : 18 - shared));
		if (!vip) {
			for (int i = 0; i < 6; i++) {
				assert(points[i].key);
				assert(points[i].funcs[shared && i == slot].func == &turbo_ready);
			}
			assert(existing[0].func == &step);
		}
	}
	return 0;
}
