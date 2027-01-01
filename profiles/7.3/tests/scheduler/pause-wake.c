// SPDX-License-Identifier: GPL-2.0-only
/*
 * Host model for the real try_drain_rqs(). Every kernel call is a point where
 * pause_cpus() or kthread_stop() on another CPU may run, and each run injects
 * the request at a different point.
 */
#include <setjmp.h>
#include <stdbool.h>
#include <stdio.h>

#define __ref
#define TASK_RUNNING 0
#define TASK_INTERRUPTIBLE 1
#define for_each_cpu(cpu, mask) for ((cpu) = 0; (cpu) < 8; (cpu)++) if ((mask)->bits & (1UL << (cpu)))
#define cpumask_weight(m) __builtin_popcountl((m)->bits)
#define cpumask_empty(m) (!(m)->bits)
#define cpumask_copy(d, s) ((void)((d)->bits = (s)->bits))
#define cpumask_clear(m) ((void)((m)->bits = 0))
#define cpumask_andnot(d, a, b) ((void)((d)->bits = (a)->bits & ~(b)->bits))
#define raw_spin_lock_irqsave(l, f) ({ point(); (f) = 0; *(l) = 1; })
#define raw_spin_unlock_irqrestore(l, f) ({ (void)(f); *(l) = 0; point(); })
#define set_current_state(s) ({ point(); state = (s); point(); })
#define __set_current_state(s) set_current_state(s)

typedef struct { unsigned long bits; } cpumask_t;
struct pause_thread_data { cpumask_t cpus_to_drain; };

static struct pause_thread_data drain_data;
static int drain_pending_lock, state, now, inject_at, drained[8];
static bool stop, want_stop, requested, fired;
static jmp_buf blocked;

static void point(void)
{
	if (now++ != inject_at || drain_pending_lock)
		return;
	fired = true;
	if (want_stop) {
		stop = true;
	} else {	/* pause_cpus() */
		drain_data.cpus_to_drain.bits |= 1UL << 1;
		drained[1] = 0;
		requested = true;
	}
	state = TASK_RUNNING;	/* wake_up_process() */
}

static bool kthread_should_stop(void) { point(); return stop; }

static void schedule(void)
{
	point();
	if (state != TASK_RUNNING)
		longjmp(blocked, 1);	/* nobody is left to wake the thread */
}

static int cpu_drain_rq(unsigned int cpu)
{
	drained[cpu]++;
	point();	/* tasks may be queued and the CPU paused again */
	return 0;
}

#include "drain.inc"

static int check(const char *name, unsigned long pending, bool kill)
{
	int lost = 0, runs = 0;

	for (inject_at = 0;; inject_at++) {
		volatile bool returned = false;

		drain_data.cpus_to_drain.bits = pending;
		drain_pending_lock = state = now = 0;
		stop = requested = fired = false;
		want_stop = kill;
		for (int i = 0; i < 8; i++)
			drained[i] = 0;
		if (!setjmp(blocked)) {
			try_drain_rqs(&drain_data);
			returned = true;
		}
		if (now <= inject_at)
			break;
		if (!fired)
			continue;
		runs++;
		if (kill ? !returned : (requested && !drained[1]))
			lost++;
	}
	printf("%s %s: terlewat %d dari %d titik\n", lost ? "GAGAL" : "LULUS", name, lost, runs);
	return lost || !runs;
}

int main(void)
{
	int failed = 0;

	failed += check("permintaan saat menganggur", 0, false);
	failed += check("CPU sama saat dikosongkan", 1UL << 1, false);
	failed += check("CPU lain saat dikosongkan", 1UL << 2, false);
	failed += check("penghentian utas", 0, true);
	return !!failed;
}
