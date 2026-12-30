// SPDX-License-Identifier: GPL-2.0-only
/*
 * Drive the unmodified trans/ux.c and trans/balance.c from many threads.
 * This module owns the Rust Binder tracepoints and the scheduler table that
 * they import. It calls the table from the hooks of the real scheduler, as
 * scheduler.ko does. Rust Binder and VIP are not part of the test.
 */
#include <linux/delay.h>
#include <linux/kthread.h>
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/random.h>
#include <linux/sched/task.h>
#include <linux/seq_file.h>
#include <uapi/linux/sched/types.h>
#include <sched/sched.h>

#include <trace/hooks/rust_binder.h>
#include <trace/hooks/sched.h>
#include "eas/balance.h"
#include "trans_sched.h"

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
static atomic_long_t calls, lent, nested, seen, oneway, respawn, bad, asked;

/* Stands in for the MediaTek policy and checks how balance.c calls it. */
int mtk_can_migrate_task(struct task_struct *p, int dst)
{
	int src = task_cpu(p);

	lockdep_assert_rq_held(cpu_rq(src));
	atomic_long_inc(&asked);
	/* Never from the big cluster (2 and 3) to the small one. */
	if (src == dst || (src > 1 && dst < 2) || p == cpu_rq(src)->curr)
		atomic_long_inc(&bad);
	return cpumask_test_cpu(dst, p->cpus_ptr) && !task_on_cpu(cpu_rq(src), p) &&
	       !task_current_donor(cpu_rq(src), p) && !task_is_blocked(p);
}
EXPORT_SYMBOL_GPL(mtk_can_migrate_task);

#define CALL(slot, type, ...)							\
({										\
	type hook;								\
										\
	rcu_read_lock();							\
	hook = (type)rcu_dereference(g_trans_sched_interface.slot);		\
	if (hook)								\
		hook(__VA_ARGS__);						\
	rcu_read_unlock();							\
})

typedef void (*queue_fn)(void *data, struct rq *rq, struct task_struct *p, int flags);
typedef void (*tick_fn)(void *data, struct rq *rq);
typedef bool (*newidle_fn)(void *data, struct rq *rq, struct rq_flags *rf, int *pulled,
			   int *done);

static void on_enqueue(void *data, struct rq *rq, struct task_struct *p, int flags)
{
	CALL(enqueue_task, queue_fn, NULL, rq, p, flags);
}

static void on_dequeue(void *data, struct rq *rq, struct task_struct *p, int flags)
{
	CALL(dequeue_task, queue_fn, NULL, rq, p, flags);
}

static void on_tick(void *data, struct rq *rq)
{
	CALL(tick_balance, tick_fn, NULL, rq);
}

static void on_newidle(void *data, struct rq *rq, struct rq_flags *rf, int *pulled, int *done)
{
	if (cpu_active(cpu_of(rq)) && !rq->ttwu_pending)
		CALL(newidle_balance, newidle_fn, NULL, rq, rf, pulled, done);
}

/*
 * Wait time of a UX task behind a realtime task on CPU 0 while CPU 2 runs
 * ordinary work. The task may use both CPUs once it is queued.
 */
static struct task_struct *waiter;
static u64 started;
static bool measuring, spinning, borrowing;
static int ran_on;
static long naps;

atomic_long_t ux_locks;	/* Remote locks taken by balance.c. */
EXPORT_SYMBOL_GPL(ux_locks);

static int waiter_fn(void *unused)
{
	u32 share = 0;

	while (!kthread_should_stop()) {
		set_current_state(TASK_INTERRUPTIBLE);
		schedule();
		WRITE_ONCE(started, ktime_get_ns());
		/* Let CPU 2 find no UX task here, then receive a Binder call. */
		if (READ_ONCE(borrowing)) {
			WRITE_ONCE(ran_on, raw_smp_processor_id());
			mdelay(8);
			trace_android_vh_rust_binder_inherit_priority(plain, current, &share);
		}
		while (READ_ONCE(spinning)) {
			WRITE_ONCE(ran_on, raw_smp_processor_id());
			cpu_relax();
		}
		if (share)
			trace_android_vh_rust_binder_release_priority(current, share);
		share = 0;
	}
	return 0;
}

static int blocker_fn(void *unused)
{
	sched_set_fifo_low(current);
	while (!kthread_should_stop()) {
		set_current_state(TASK_INTERRUPTIBLE);
		schedule();
		if (READ_ONCE(measuring))
			mdelay(40);
	}
	return 0;
}

static int hog_fn(void *unused)
{
	while (!kthread_should_stop())
		cpu_relax();
	return 0;
}

static struct task_struct *spawn(int (*fn)(void *unused), int cpu)
{
	struct task_struct *p = kthread_create(fn, NULL, "ux-t%d", cpu);

	if (IS_ERR(p))
		return NULL;
	kthread_bind(p, cpu);
	wake_up_process(p);
	return p;
}

static int wait_show(struct seq_file *m, void *unused)
{
	struct task_struct *blocker = spawn(blocker_fn, 0), *hog = spawn(hog_fn, 2);
	u64 begin, delay, sum = 0, max = 0;
	const int rounds = 40;

	if (!blocker || !hog)
		return -ENOMEM;
	set_cpus_allowed_ptr(current, cpumask_of(1));
	WRITE_ONCE(measuring, true);
	for (int i = 0; i < rounds; i++) {
		msleep(20);
		set_cpus_allowed_ptr(waiter, cpumask_of(0));
		WRITE_ONCE(started, 0);
		wake_up_process(blocker);
		mdelay(2);
		begin = ktime_get_ns();
		wake_up_process(waiter);
		set_cpus_allowed_ptr(waiter, to_cpumask(&(unsigned long){ BIT(0) | BIT(2) }));
		while (!READ_ONCE(started))
			usleep_range(100, 200);
		delay = READ_ONCE(started) - begin;
		sum += delay;
		max = max(max, delay);
		msleep(60);
	}
	WRITE_ONCE(measuring, false);
	kthread_stop(blocker);
	kthread_stop(hog);
	seq_printf(m, "%llu %llu\n", sum / rounds / 1000, max / 1000);
	return 0;
}

static int napper_fn(void *unused)
{
	while (!kthread_should_stop()) {
		usleep_range(100, 150);
		WRITE_ONCE(naps, naps + 1);
	}
	return 0;
}

/*
 * One UX task runs on CPU 0 with ordinary work behind it, while CPU 2 keeps
 * going idle. Report the idle entries and the remote locks. Then preempt the
 * UX task without another enqueue and count how often it reaches CPU 2. The
 * task has a tag from the HAL or gets one from a Binder call while it runs.
 */
static int alone_show(struct seq_file *m, void *unused)
{
	struct task_struct *hog = spawn(hog_fn, 0), *napper = spawn(napper_fn, 2);
	struct task_struct *blocker = spawn(blocker_fn, 0);
	const struct cpumask both = { .bits = { BIT(0) | BIT(2) } };
	long nap = 0, lock = 0, moved = 0;
	const int rounds = 20;

	if (!hog || !napper || !blocker)
		return -ENOMEM;
	set_cpus_allowed_ptr(current, cpumask_of(1));
	sched_set_normal(hog, 19);
	sched_set_normal(waiter, -20);
	WRITE_ONCE(borrowing, !!m->private);
	for (int i = 0; i < rounds; i++) {
		u64 end;

		set_cpus_allowed_ptr(waiter, cpumask_of(0));
		WRITE_ONCE(ran_on, -1);
		WRITE_ONCE(spinning, true);
		wake_up_process(waiter);
		while (READ_ONCE(ran_on))
			usleep_range(100, 200);
		/* A later affinity change would enqueue the task again. */
		if (READ_ONCE(borrowing))
			set_cpus_allowed_ptr(waiter, &both);
		nap -= READ_ONCE(naps);
		lock -= atomic_long_read(&ux_locks);
		msleep(15);
		nap += READ_ONCE(naps);
		lock += atomic_long_read(&ux_locks);

		set_cpus_allowed_ptr(waiter, &both);
		WRITE_ONCE(measuring, true);
		wake_up_process(blocker);
		end = ktime_get_ns() + 25 * NSEC_PER_MSEC;
		while (READ_ONCE(ran_on) != 2 && ktime_get_ns() < end)
			usleep_range(100, 200);
		moved += READ_ONCE(ran_on) == 2;
		WRITE_ONCE(measuring, false);
		WRITE_ONCE(spinning, false);
		msleep(60);
	}
	sched_set_normal(waiter, 0);
	WRITE_ONCE(borrowing, false);
	kthread_stop(blocker);
	kthread_stop(napper);
	kthread_stop(hog);
	seq_printf(m, "%ld %ld %ld\n", nap, lock, moved);
	return 0;
}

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
	static bool running;

	/* The first read comes from init, before the HAL load starts. */
	if (!running) {
		running = true;
		for (int i = 0; i < NR; i++)
			start(i);
		kthread_run(keeper, NULL, "ux-keeper");
	}
	for (int i = 0; i < SENDERS; i++) {
		struct task_struct *p = peer_get(i);

		seq_printf(m, "%d ", p ? task_pid_nr(p) : 0);
		if (p)
			put_task_struct(p);
	}
	seq_printf(m, "\ncalls=%ld lent=%ld nested=%ld seen=%ld oneway=%ld respawn=%ld asked=%ld bad=%ld\n",
		   atomic_long_read(&calls), atomic_long_read(&lent), atomic_long_read(&nested),
		   atomic_long_read(&seen), atomic_long_read(&oneway),
		   atomic_long_read(&respawn), atomic_long_read(&asked),
		   atomic_long_read(&bad));
	return 0;
}

static int waiter_show(struct seq_file *m, void *unused)
{
	seq_printf(m, "%d %d\n", task_pid_nr(waiter), task_pid_nr(plain));
	return 0;
}

/* The guest never unloads this module. */
static int __init race_init(void)
{
	int ret;

	plain = kthread_run(idle, NULL, "ux-plain");
	if (IS_ERR(plain))
		return PTR_ERR(plain);
	waiter = kthread_run(waiter_fn, NULL, "ux-waiter");
	if (IS_ERR(waiter))
		return PTR_ERR(waiter);
	ret = register_trace_android_rvh_enqueue_task(on_enqueue, NULL) ?:
	      register_trace_android_rvh_dequeue_task(on_dequeue, NULL) ?:
	      register_trace_android_rvh_sched_newidle_balance(on_newidle, NULL) ?:
	      register_trace_android_vh_scheduler_tick(on_tick, NULL);
	if (ret)
		return ret;
	proc_create_single("ux_waiter", 0444, NULL, waiter_show);
	proc_create_single("ux_wait", 0444, NULL, wait_show);
	proc_create_single("ux_alone", 0444, NULL, alone_show);
	proc_create_single_data("ux_borrow", 0444, NULL, alone_show, &borrowing);
	proc_create_single("ux_race", 0444, NULL, show);
	return 0;
}
module_init(race_init);

MODULE_DESCRIPTION("Concurrent load for the Transsion UX module");
MODULE_LICENSE("GPL");
