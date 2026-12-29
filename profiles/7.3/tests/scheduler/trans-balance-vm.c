// SPDX-License-Identifier: GPL-2.0-only
/*
 * Build the unmodified trans/balance.c for a guest whose CPUs all have the
 * same capacity. Treat CPU 0 and 1 as the small cluster. Count the locks
 * taken on other CPUs.
 */
#include <sched/sched.h>

#undef arch_scale_cpu_capacity
#define arch_scale_cpu_capacity(cpu) ((cpu) < 2 ? 512UL : 1024UL)

extern atomic_long_t ux_locks;
#define rq_lock(rq, rf)						\
do {								\
	if (cpu_of(rq) != raw_smp_processor_id())		\
		atomic_long_inc(&ux_locks);			\
	(rq_lock)(rq, rf);					\
} while (0)

#include "../trans/balance.c"
