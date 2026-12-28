// SPDX-License-Identifier: GPL-2.0-only
/* Layanan kernel tiruan untuk check-sugov-start.py. */
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#define NR_CPUS 8
#define NSEC_PER_USEC 1000L
#define nr_cpumask_bits NR_CPUS

typedef unsigned long long u64;
typedef long long s64;

struct mutex { bool held; };
struct gov_attr_set { struct mutex update_lock; };
struct sugov_tunables {
	struct gov_attr_set attr_set;
	unsigned int up_rate_limit_us, down_rate_limit_us;
};
struct sugov_policy {
	struct sugov_tunables *tunables;
	s64 up_rate_delay_ns, down_rate_delay_ns;
	u64 last_freq_update_time;
	unsigned int next_freq, cached_raw_freq;
	bool work_in_progress, limits_changed, need_freq_update;
};
struct update_util_data { int unused; };
struct sugov_cpu {
	struct update_util_data update_util;
	struct sugov_policy *sg_policy;
	unsigned int cpu;
};
struct cpufreq_policy { unsigned int cpus; void *governor_data; };
struct cfs_rq { unsigned int h_nr_queued, h_nr_runnable; };
struct rq { unsigned int nr_running; struct cfs_rq cfs; };

static struct sugov_cpu sugov_cpu[NR_CPUS];
static struct rq runqueues[NR_CPUS];
static struct sugov_policy sg_policy;
static unsigned int policy_cpus;
static bool prev_idle;
static int bad_hook, hooks, unlocked;

#define per_cpu(var, cpu) ((var)[cpu])
#define cpu_rq(cpu) (&runqueues[cpu])
#define for_each_cpu(cpu, mask) \
	for ((cpu) = 0; ((cpu) = next_cpu(cpu, mask)) < NR_CPUS; (cpu)++)
#define policy_is_shared(policy) (__builtin_popcount((policy)->cpus) > 1)

static unsigned int next_cpu(unsigned int cpu, unsigned int mask)
{
	while (cpu < NR_CPUS && !(mask & (1u << cpu)))
		cpu++;
	return cpu;
}

static __attribute__((unused)) struct mutex *mutex_enter(struct mutex *lock)
{
	lock->held = true;
	return lock;
}

static __attribute__((unused)) void mutex_exit(struct mutex **lock)
{
	(*lock)->held = false;
}

#define guard(type) \
	struct type *scope __attribute__((cleanup(type##_exit), unused)) = type##_enter

static void sugov_update_shared(struct update_util_data *hook, u64 time,
				unsigned int flags)
{
}
static void sugov_update_single_perf(struct update_util_data *hook, u64 time,
				     unsigned int flags)
{
}

/* Dipanggil setelah batas laju disalin ke policy. */
static void update_min_rate_limit_ns(struct sugov_policy *policy)
{
	if (!policy->tunables->attr_set.update_lock.held)
		unlocked++;
}

/* Hook langsung aktif: semua CPU policy harus sudah siap. */
static void cpufreq_add_update_util_hook(int cpu, struct update_util_data *data,
		void (*func)(struct update_util_data *, u64, unsigned int))
{
	unsigned int j;

	hooks++;
	if (func != (__builtin_popcount(policy_cpus) > 1 ?
		     sugov_update_shared : sugov_update_single_perf))
		bad_hook++;
	for_each_cpu(j, policy_cpus)
		if (sugov_cpu[j].cpu != j || sugov_cpu[j].sg_policy != &sg_policy)
			bad_hook++;
}

static bool mtk_available_idle_cpu(int cpu)
{
	return cpu == 1 && prev_idle;
}

static bool mtk_cpus_share_cache(int a, int b)
{
	return true;
}

#include "sugov-start.inc"

static int start(unsigned int cpus)
{
	struct sugov_tunables tunables = {
		.up_rate_limit_us = 500, .down_rate_limit_us = 2000,
	};
	struct cpufreq_policy policy = { cpus, &sg_policy };

	memset(sugov_cpu, 0xff, sizeof(sugov_cpu));
	memset(&sg_policy, 0, sizeof(sg_policy));
	sg_policy.tunables = &tunables;
	policy_cpus = cpus;
	hooks = 0;
	return sugov_start(&policy) || hooks != __builtin_popcount(cpus) ||
	       sg_policy.up_rate_delay_ns != 500000 ||
	       sg_policy.down_rate_delay_ns != 2000000 ||
	       tunables.attr_set.update_lock.held;
}

static int wake(unsigned int running, unsigned int queued,
		unsigned int runnable, int sync)
{
	runqueues[0] = (struct rq){ running, { queued, runnable } };
	return mtk_wake_affine_idle(0, 1, sync);
}

int main(int argc, char **argv)
{
	int bad = 0;

	if (!strcmp(argv[1], "sync")) {
		bad |= wake(1, 1, 1, 1) != 0;
		bad |= wake(2, 2, 1, 1) != 0;	/* satu task tertunda */
		bad |= wake(2, 2, 2, 1) != nr_cpumask_bits;
		bad |= wake(2, 1, 1, 1) != nr_cpumask_bits; /* satu task RT */
		bad |= wake(2, 2, 1, 0) != nr_cpumask_bits;
		prev_idle = true;
		bad |= wake(2, 2, 2, 1) != 1;
	} else {
		bad = start(0x0f) || start(0x70) || start(0x80);
		bad |= !strcmp(argv[1], "hook") ? bad_hook : unlocked;
	}
	if (bad)
		fprintf(stderr, "kasus %s menyimpang\n", argv[1]);
	return !!bad;
}
