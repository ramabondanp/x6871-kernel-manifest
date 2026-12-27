// SPDX-License-Identifier: GPL-2.0-only
/*
 * Drive the unmodified trans/ux.c from many threads. This module owns the
 * Rust Binder tracepoints and the scheduler table that ux.c imports. Rust
 * Binder, the runqueue and VIP are not part of the test.
 */
#include <linux/delay.h>
#include <linux/kthread.h>
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/random.h>
#include <linux/sched/task.h>
#include <linux/seq_file.h>

#define CREATE_TRACE_POINTS
#include <trace/hooks/vendor_hooks.h>
#include <linux/tracepoint.h>
#include <trace/hooks/rust_binder.h>
#include "trans_sched.h"

EXPORT_TRACEPOINT_SYMBOL_GPL(android_vh_rust_binder_oneway);
EXPORT_TRACEPOINT_SYMBOL_GPL(android_vh_rust_binder_inherit_priority);
EXPORT_TRACEPOINT_SYMBOL_GPL(android_vh_rust_binder_release_priority);

struct trans_sched_interface g_trans_sched_interface;
EXPORT_SYMBOL(g_trans_sched_interface);

#define UX_BIT	8
#define NR	12
#define DEPTH	4
#define SENDERS	4	/* Only the first threads get tags from the HAL load. */

typedef void (*wake_fn)(void *data, struct rq *rq, struct task_struct *p, bool *preempt,
			bool *ignore, int flags, struct sched_entity *se,
			struct sched_entity *pse);
typedef void (*dequeue_fn)(void *data, struct rq *rq, struct task_struct *p, int flags);

static struct task_struct *peers[NR];	/* Holds a reference. */
static DEFINE_SPINLOCK(peer_lock);
static struct task_struct *runners[NR], *plain;
static atomic_long_t calls, lent, nested, seen, oneway, respawn, bad;

static struct task_struct *peer_get(int i)
{
	struct task_struct *p;

	spin_lock(&peer_lock);
	p = peers[i];
	if (p)
		get_task_struct(p);
	spin_unlock(&peer_lock);
	return p;
}

static void peer_set(int i, struct task_struct *p)
{
	struct task_struct *old;

	if (p)
		get_task_struct(p);
	spin_lock(&peer_lock);
	old = peers[i];
	peers[i] = p;
	spin_unlock(&peer_lock);
	if (old)
		put_task_struct(old);
}

/*
 * Scheduler readers run with interrupts off, as under the runqueue lock.
 * A wakeup also reads the tags of a task that runs on another CPU.
 */
static bool tagged(struct task_struct *p)
{
	bool preempt = false, ignore = false;
	dequeue_fn dequeue;
	unsigned long flags;
	wake_fn wake;

	local_irq_save(flags);
	rcu_read_lock();
	wake = (wake_fn)rcu_dereference(g_trans_sched_interface.check_preempt_wakeup);
	if (wake)
		wake(plain, NULL, p, &preempt, &ignore, 0, NULL, NULL);
	dequeue = (dequeue_fn)rcu_dereference(g_trans_sched_interface.dequeue_task);
	if (dequeue && p == current) {
		__set_current_state(TASK_UNINTERRUPTIBLE);
		dequeue(NULL, NULL, current, 0);
		__set_current_state(TASK_RUNNING);
	}
	rcu_read_unlock();
	local_irq_restore(flags);
	return preempt;
}

static void end_oneway(void)
{
	u32 cookie = 0;

	trace_android_vh_rust_binder_oneway(NULL, NULL, current, &cookie);
}

static int worker(void *arg)
{
	int self = (long)arg, life = 200 + get_random_u32_below(2000);
	u32 state[DEPTH];

	/* One RT caller without a tag exercises the fallback. */
	if (self == SENDERS)
		sched_set_fifo_low(current);
	while (life-- && !kthread_should_stop()) {
		int depth = 1 + get_random_u32_below(DEPTH), i;
		struct task_struct *from;
		u32 cookie = 0;

		for (i = 0; i < depth; i++) {
			state[i] = 0;
			from = peer_get(get_random_u32_below(NR));
			if (!from)
				continue;
			if (from != current)
				trace_android_vh_rust_binder_inherit_priority(from, current,
									     &state[i]);
			for (int n = 0; n < 8; n++)
				tagged(from);
			put_task_struct(from);
			atomic_long_inc(&calls);
			if (state[i] & ~UX_BIT)
				atomic_long_inc(&bad);
			if (state[i])
				atomic_long_inc(i ? &nested : &lent);
			if (tagged(current))
				atomic_long_inc(&seen);
			if (!get_random_u32_below(4))
				cond_resched();
		}
		while (i--)
			if (state[i])
				trace_android_vh_rust_binder_release_priority(current, state[i]);

		/* One-way traffic never overlaps a synchronous stack. */
		from = peer_get(get_random_u32_below(NR));
		if (from) {
			trace_android_vh_rust_binder_oneway(from, from, NULL, &cookie);
			trace_android_vh_rust_binder_oneway(NULL, from, current, &cookie);
			end_oneway();
			atomic_long_inc(&oneway);
			put_task_struct(from);
		}
		/* The HAL never tags these threads, so nothing may remain. */
		if (self > SENDERS && tagged(current))
			atomic_long_inc(&bad);
		if (!get_random_u32_below(8))
			usleep_range(50, 200);
		else
			cond_resched();
	}
	end_oneway();
	while (!kthread_should_stop())
		schedule_timeout_interruptible(1);
	return 0;
}

static void start(int i)
{
	struct task_struct *p = kthread_run(worker, (void *)(long)i, "ux%d", i);

	runners[i] = IS_ERR(p) ? NULL : p;
	peer_set(i, runners[i]);
}

static void stop(int i)
{
	if (runners[i])
		kthread_stop(runners[i]);
	runners[i] = NULL;
	peer_set(i, NULL);
}

static int keeper(void *unused)
{
	while (!kthread_should_stop()) {
		int i = get_random_u32_below(NR);

		stop(i);
		start(i);
		atomic_long_inc(&respawn);
		msleep(20);
	}
	return 0;
}

static int idle(void *unused)
{
	while (!kthread_should_stop())
		msleep(20);
	return 0;
}

static int show(struct seq_file *m, void *unused)
{
	for (int i = 0; i < SENDERS; i++) {
		struct task_struct *p = peer_get(i);

		seq_printf(m, "%d ", p ? task_pid_nr(p) : 0);
		if (p)
			put_task_struct(p);
	}
	seq_printf(m, "\ncalls=%ld lent=%ld nested=%ld seen=%ld oneway=%ld respawn=%ld bad=%ld\n",
		   atomic_long_read(&calls), atomic_long_read(&lent), atomic_long_read(&nested),
		   atomic_long_read(&seen), atomic_long_read(&oneway),
		   atomic_long_read(&respawn), atomic_long_read(&bad));
	return 0;
}

/* The guest never unloads this module. */
static int __init race_init(void)
{
	plain = kthread_run(idle, NULL, "ux-plain");
	if (IS_ERR(plain))
		return PTR_ERR(plain);
	for (int i = 0; i < NR; i++)
		start(i);
	kthread_run(keeper, NULL, "ux-keeper");
	proc_create_single("ux_race", 0444, NULL, show);
	return 0;
}
module_init(race_init);

MODULE_DESCRIPTION("Concurrent load for the Transsion UX module");
MODULE_LICENSE("GPL");
