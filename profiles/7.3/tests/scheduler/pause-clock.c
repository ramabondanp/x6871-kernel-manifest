// SPDX-License-Identifier: GPL-2.0-only
/* Host model of two runqueues for the real migrate_tasks() drain loop. */
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>

#define KERNEL_VERSION(a, b, c) (((a) << 16) + ((b) << 8) + (c))
#define LINUX_VERSION_CODE TARGET
#define __acquires(...)
#define __releases(...)
#define __must_hold(...)
#define unlikely(x) (x)
#define DEQUEUE_NOCLOCK 0x08
#define RETRY_TASK ((struct task_struct *)-1L)
#define WARN_ON(cond) ({ if (cond) abort(); 0; })
#define WARN_ON_ONCE(cond) ({ bool __c = (cond); warnings += __c; __c; })
#define lockdep_assert_rq_held(rq) ((void)(rq))
#define lockdep_pin_lock(lock) 0
#define lockdep_unpin_lock(lock, cookie) ((void)(cookie))
#define lockdep_repin_lock(lock, cookie) ((void)(cookie))
#define assert_balance_callbacks_empty(rq) ((void)(rq))
#define scx_rq_clock_invalidate(rq) ((void)(rq))
#define trace_android_rvh_migrate_queued_task(...) ((void)0)
#define trace_sched_pause_pick_task_enabled() 0
#define trace_sched_pause_pick_task(...) ((void)0)
#define trace_sched_pause_mig_task_enabled() 0
#define trace_sched_pause_mig_task(...) ((void)0)
#define wakeup_preempt(rq, p, flags) ((void)(rq))

#include "flags.inc"

struct list_head { struct list_head *next, *prev; };
#define LIST_HEAD(name) struct list_head name = { &(name), &(name) }
#define list_first_entry(head, type, member) \
	((type *)((char *)(head)->next - offsetof(type, member)))

static bool list_empty(struct list_head *head) { return head->next == head; }

static void list_add(struct list_head *item, struct list_head *head)
{
	item->next = head->next;
	item->prev = head;
	head->next->prev = item;
	head->next = item;
}

static void list_del_init(struct list_head *item)
{
	item->prev->next = item->next;
	item->next->prev = item->prev;
	item->next = item->prev = item;
}

struct rq;
struct task_struct {
	struct { struct list_head group_node; } se;
	struct rq *rq;
	bool queued, pinned;
	int pi_lock;
};

struct rq {
	struct task_struct *stop, *idle;
	unsigned int clock_update_flags;
	int cpu, nr_running, lock;
};

struct rq_flags { unsigned long flags; int cookie; unsigned int clock_update_flags; };

static struct rq rqs[2];
static struct task_struct tasks[8];
static int warnings, ntasks, moved_to_dead;
static bool retry_once, stay_once;

#define cpu_rq(c) (&rqs[c])
#define cpu_of(rq) ((rq)->cpu)
#define task_rq(p) ((p)->rq)
#define task_cpu(p) ((p)->rq->cpu)
#define set_task_cpu(p, c) ((p)->rq = cpu_rq(c))
#define task_on_rq_queued(p) ((p)->queued)
#define is_per_cpu_kthread(p) ((p)->pinned)
#define is_migration_disabled(p) ((void)(p), false)
#define raw_spin_lock(l) ((void)(*(l))++)
#define raw_spin_unlock(l) ((void)(*(l))--)
#define __select_fallback_rq(cpu, p) ((void)(p), 1 - (cpu))
#define select_fallback_rq(cpu, p) ((void)(p), 1 - (cpu))

static void raw_spin_rq_lock(struct rq *rq)
{
	if (rq->lock++)
		abort();
}

static void raw_spin_rq_unlock(struct rq *rq)
{
	if (--rq->lock)
		abort();
	/* Another CPU takes and drops the lock, which clears RQCF_UPDATED. */
	rq->clock_update_flags &= RQCF_REQ_SKIP | RQCF_ACT_SKIP;
}

static void update_rq_clock(struct rq *rq) { rq->clock_update_flags |= RQCF_UPDATED; }
static void assert_clock_updated(struct rq *rq);

static void deactivate_task(struct rq *rq, struct task_struct *p, int flags)
{
	if (!(flags & DEQUEUE_NOCLOCK))
		update_rq_clock(rq);
	assert_clock_updated(rq);	/* rq_clock() in update_curr() */
	p->queued = false;
	rq->nr_running--;
}

static void activate_task(struct rq *rq, struct task_struct *p, int flags)
{
	if (!(flags & DEQUEUE_NOCLOCK))
		update_rq_clock(rq);
	assert_clock_updated(rq);
	p->queued = true;
	rq->nr_running++;
}

static struct task_struct *pick_task(struct rq *rq, struct rq_flags *rf)
{
	(void)rf;
	if (retry_once) {
		retry_once = false;
		return RETRY_TASK;
	}
	for (int i = 0; i < ntasks; i++)
		if (tasks[i].rq == rq && tasks[i].queued)
			return &tasks[i];
	return rq->idle;
}

static struct rq *move_queued_task(struct rq *rq, struct rq_flags *rf,
				   struct task_struct *p, int new_cpu);

static struct rq *__migrate_task(struct rq *rq, struct rq_flags *rf,
				 struct task_struct *p, int dest_cpu)
{
	if (stay_once) {	/* is_cpu_allowed() turned false */
		stay_once = false;
		return rq;
	}
	return move_queued_task(rq, rf, p, dest_cpu);
}

#include "funcs.inc"

static int check(const char *name, int movable, int pinned, bool retry, bool stay)
{
	static struct task_struct stop, idle;
	struct rq_flags rf;
	int ok, left = pinned + stay;

	ntasks = movable + pinned;
	warnings = moved_to_dead = 0;
	retry_once = retry;
	stay_once = stay;
	for (int i = 0; i < 2; i++)
		rqs[i] = (struct rq){ .cpu = i, .stop = &stop, .idle = &idle, .nr_running = 1 };
	for (int i = 0; i < ntasks; i++) {
		tasks[i] = (struct task_struct){ .rq = &rqs[0], .queued = true, .pinned = i < pinned };
		rqs[0].nr_running++;
	}
	rq_lock(&rqs[0], &rf);
	migrate_tasks(&rqs[0], &rf);
	rq_unlock(&rqs[0], &rf);
	for (int i = 0; i < ntasks; i++)
		moved_to_dead += tasks[i].rq == &rqs[0];
	ok = !warnings && moved_to_dead == left && rqs[0].nr_running == 1 + left &&
	     rqs[1].nr_running == 1 + ntasks - left && rqs[0].stop == &stop;
	printf("%s %s: peringatan %d, tersisa %d\n", ok ? "LULUS" : "GAGAL", name, warnings,
	       moved_to_dead);
	return !ok;
}

int main(void)
{
	int failed = 0;

	failed += check("satu tugas", 1, 0, false, false);
	failed += check("lima tugas", 5, 0, false, false);
	failed += check("tugas terikat CPU", 0, 1, false, false);
	failed += check("tugas campuran", 3, 1, false, false);
	failed += check("pemilihan diulang", 3, 0, true, false);
	failed += check("tugas batal pindah", 3, 0, false, true);
	return !!failed;
}
