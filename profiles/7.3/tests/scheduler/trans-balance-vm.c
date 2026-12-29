// SPDX-License-Identifier: GPL-2.0-only
/*
 * Build the unmodified trans/balance.c for a guest whose CPUs all have the
 * same capacity. Treat CPU 0 and 1 as the small cluster.
 */
#include <sched/sched.h>

#undef arch_scale_cpu_capacity
#define arch_scale_cpu_capacity(cpu) ((cpu) < 2 ? 512UL : 1024UL)

#include "../trans/balance.c"
