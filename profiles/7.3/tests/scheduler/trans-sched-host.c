// SPDX-License-Identifier: GPL-2.0-only
/*
 * Single-threaded host fixture for the actual ioctl and wakeup bodies.
 * Use a single hash bucket, synchronous RCU reclamation and counted
 * handles. This checks control flow, not kernel locking or user access.
 */
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include "trans_sched_abi.h"
#include "trans_ux_policy.h"
typedef __u8 u8;
typedef __u32 u32;
typedef __u64 u64;

struct pid {
	int refs;
	struct task_struct *task;
};
struct sched_entity {
	u64 sum_exec_runtime;
	bool sched_delayed;
};
struct task_struct {
	struct pid *thread_pid;
	u64 start_boottime;
	unsigned int uid;
	int prio, flags, pid, tgid, __state, refs;
	bool blocked, queued;
	struct sched_entity se;
};
static struct pid pids[520];
static struct task_struct tasks[520];
struct rcu_head {
	int dummy;
};
struct rq {
	struct task_struct *donor, *curr, *cfs_tasks;
	unsigned int nr_running;
};
struct file;
struct hlist_node {
	void *next;
	void **head;
};

static unsigned int uid;
static bool locked, oom;
#define PF_EXITING 4
#define TASK_RUNNING 0
#define TASK_COMM_LEN 16
#define PIDTYPE_PID 0
#define __user
#define DEFINE_HASHTABLE(name, bits) void *name
#define DEFINE_SPINLOCK(name) int name
#define spin_lock(s) assert(!(*(s))++)
#define spin_unlock(s) assert((*(s))-- == 1)
#define task_uid(p) ((p)->uid)
#define __kuid_val(u) (u)
#define kfree_rcu(p, member) free(p)
#define kzalloc_obj(o, flags) kzalloc(sizeof(o), flags)
#define DEFINE_MUTEX(name) int name
#define mutex_lock(m)            \
	do {                     \
		(void)(m);       \
		assert(!locked); \
		locked = true;   \
	} while (0)
#define mutex_unlock(m)         \
	do {                    \
		assert(locked); \
		locked = false; \
	} while (0)
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x, v) ((x) = (v))
#define hash_for_each_possible_rcu(tab, r, member, key, ...) \
	for ((r) = (tab); (r); (r) = (r)->node.next)
#define hash_for_each_safe(tab, b, save, r, member)       \
	for ((b) = 0, (r) = (tab);                        \
	     (r) && ((save) = (void *)(r)->node.next, 1); \
	     (r) = (void *)(save), (b)++)
/* Both records embed the hash node as their first field. */
#define hash_add_rcu(tab, n, key)  \
	do {                       \
		(n)->next = (tab); \
		(n)->head = &(tab); \
		(tab) = (n);       \
	} while (0)
#define hash_del_rcu(n)                                    \
	do {                                               \
		void **i = (n)->head;                      \
		while (*i != (n))                          \
			i = &((struct hlist_node *)*i)->next; \
		*i = (n)->next;                            \
	} while (0)
#define container_of(p, t, m) ((t *)((char *)(p) - offsetof(t, m)))
#define call_rcu(h, f) f(h)
#define rcu_read_lock() ((void)0)
#define rcu_read_unlock() ((void)0)
#define kzalloc(n, flags) (oom ? NULL : calloc(1, n))
#define kfree free
#define thread_group_leader(p) ((p)->pid == (p)->tgid)
#define scnprintf snprintf
#define current_euid() uid
#define GLOBAL_ROOT_UID 0
#define uid_eq(a, b) ((a) == (b))
#define pr_info_ratelimited(...) printf(__VA_ARGS__)
#define strscpy(dest, src) snprintf(dest, sizeof(dest), "%s", src)
#define strncpy_from_user(dest, src, len) \
	snprintf(dest, len, "%s", (char *)(src))
#define u64_to_user_ptr(ptr) ((void *)(uintptr_t)(ptr))
#define min_t(t, x, y) ((t)(x) < (t)(y) ? (t)(x) : (t)(y))

static char *get_task_comm(char *name, struct task_struct *p)
{
	assert(p->refs > 0);
	memcpy(name, "example", sizeof("example"));
	return name;
}

static int copy(void *d, const void *s, size_t n)
{
	assert(!locked);
	if (!d || !s)
		return 1;
	memcpy(d, s, n);
	return 0;
}
#define copy_from_user copy
#define copy_to_user copy
#define put_user(v, p)                          \
	({                                      \
		u32 tmp = (v);                  \
		copy(p, &tmp, 4) ? -EFAULT : 0; \
	})
#define get_user(v, p) copy(&(v), p, 4)

static struct pid *get_pid(struct pid *pid)
{
	pid->refs++;
	return pid;
}
static struct pid *find_get_pid(int nr)
{
	return nr > 0 && nr < 520 ? get_pid(&pids[nr]) : NULL;
}
static void put_pid(struct pid *pid)
{
	assert(--pid->refs >= 0);
}
static struct task_struct *pid_task(struct pid *pid, int type)
{
	return pid->task;
}
static struct task_struct *get_pid_task(struct pid *pid, int type)
{
	if (pid->task)
		pid->task->refs++;
	return pid->task;
}
static void put_task_struct(struct task_struct *p)
{
	assert(--p->refs >= 0);
}

/* Two fair tasks on CPU 0. CPU 1 can pull either task if eligible. */
#include "trans_balance.h"
static struct rq rqs[2];
static struct task_struct *ux_alone[2];
static bool ux_cpus[2], requested, balance = true, rq_locked;
struct rq_flags {
	struct task_struct *task;
};
#define per_cpu(var, cpu) ((var)[cpu])
#define cpu_rq(cpu) (&rqs[cpu])
#define cpu_of(rq) ((int)((rq) - rqs))
#define arch_scale_cpu_capacity(cpu) ((cpu) ? 1024 : 512)
#define cpumask_set_cpu(cpu, mask) ((*(mask))[cpu] = true)
#define cpumask_clear_cpu(cpu, mask) ((*(mask))[cpu] = false)
#define cpumask_test_cpu(cpu, mask) ((*(mask))[cpu])
#define task_rq_lock(p, rf) \
	(assert(!locked && !rq_locked && !share_lock), (rf)->task = (p), rq_locked = true, &rqs[0])
#define task_rq_unlock(rq, p, rf)                                  \
	do {                                                        \
		assert(rq_locked && (rq) == &rqs[0] && (rf)->task == (p)); \
		rq_locked = false;                                  \
	} while (0)
#define rq_lock_irqsave(rq, rf) \
	(assert(!rq_locked && !share_lock), (rf)->task = (rq)->curr, rq_locked = true)
#define rq_unlock_irqrestore(rq, rf) \
	(assert(rq_locked && (rf)->task == (rq)->curr), rq_locked = false)
#define for_each_possible_cpu(cpu) for ((cpu) = 0; (cpu) < 2; (cpu)++)
#define task_on_rq_queued(p) ((p)->queued)
#define lockdep_assert_rq_held(rq) assert(rq_locked && (rq) == &rqs[0])
#define is_migration_disabled(p) ((p)->blocked)
#define mtk_can_migrate_task(p, dst) ((dst) == 1 && !(p)->blocked)
#define list_for_each_entry_reverse(p, head, ...) \
	for (p = *(head) + 2; p > *(head) && (--p, 1); )

struct kernel_param;
static int kstrtobool(const char *s, bool *res)
{
	*res = *s == '1';
	return *s == '0' || *s == '1' ? 0 : -EINVAL;
}

extern int share_lock_held(void);
#define share_lock share_lock_held()
#include "balance.inc"
#undef share_lock

/* Check both the complete HAL request and its effect on the balance bit. */
static u32 balance_state;

static void record_request(u32 state)
{
	balance_state = state;
	trans_balance_request(state);
}

#define trans_balance_request record_request
#include "ux.inc"

int share_lock_held(void)
{
	return share_lock;
}

#define CONFIG_TRAN_SCHED_INTERFACE 1
#define IS_ENABLED(x) (x)
#define task_is_blocked(p) ((p)->blocked)
#define rcu_dereference(x) (x)
static struct {
	typeof(&ux_wakeup) check_preempt_wakeup;
} g_trans_sched_interface = { ux_wakeup };

/* Enter only when VIP would have reached its fallback label. */
static void vip_check_preempt_wakeup(void *unused, struct rq *rq,
				     struct task_struct *p, bool *preempt,
				     bool *nopreempt, int wake_flags,
				     struct sched_entity *se,
				     struct sched_entity *pse)
{
	struct task_struct *c = unused;
#include "fallback.inc"
}

#define IO(cmd, arg) \
	trans_sched_ioctl(NULL, TRANS_SCHED_##cmd, (unsigned long)(arg))
static void expect_wake(int a, int b, int expected)
{
	bool preempt = false, ignore = false;
	struct rq rq = { &tasks[a] };

	vip_check_preempt_wakeup(&tasks[a], &rq, &tasks[b], &preempt, &ignore,
				 0, NULL, NULL);
	assert(preempt + 2 * ignore == expected);
}
static void verify_guards(void)
{
	struct rq rq = { &tasks[1] };
	bool preempt = false, ignore = false;

	/* Remote donor differs from running task. */
	vip_check_preempt_wakeup(&tasks[2], &rq, &tasks[1], &preempt, &ignore,
				 0, NULL, NULL);
	assert(!preempt && !ignore);
	rq.donor = &tasks[2];
	ignore = true;
	vip_check_preempt_wakeup(&tasks[2], &rq, &tasks[1], &preempt, &ignore,
				 0, NULL, NULL);
	assert(!preempt && ignore);
	tasks[1].blocked = true;
	expect_wake(2, 1, 0);
	tasks[1].blocked = false;
	tasks[1].se.sched_delayed = true;
	expect_wake(2, 1, 0);
	tasks[1].se.sched_delayed = false;
	g_trans_sched_interface.check_preempt_wakeup = NULL;
	expect_wake(2, 1, 0);
	g_trans_sched_interface.check_preempt_wakeup = ux_wakeup;
}

/* Failed SET_TARGET calls in log order. Remap TIDs, negate WMShell requests. */
static void replay_targets(void)
{
	static const int tids[] = {
		11, 7, 12, 13, 14, -7, 15, 12, 16, 17, 18, 18, 18,
		19, -7, 19, 20, 18, 15, 18, 18, 18, 21, -7, 21, 18,
		12, 12, 15, -7, 15, 18, 22, 23, 24, 24, 23, 25, 13,
		26, 27, 27, -7, 27, 7, 28, -7, 29, 12, 29, 18, 11,
		15, 30, 11, 25, 25, 15, 25, 15, 31, 32, 18, 32, 32,
	};
	u32 state = 0;

	for (int i = 0; i < sizeof(tids) / sizeof(*tids); i++) {
		bool shell = tids[i] < 0;
		struct trans_ux_tag tag = {
			.pid = abs(tids[i]),
			.ref = shell ? 1 : 3,
			.tags = shell ? 0x500440 : 0x4000ff,
			.id = (uintptr_t)(shell ? "ux_exact_wmshell.main" : "ux_exact_sys_ab"),
		};

		assert(IO(SET_TARGET, &tag) == 0);
	}
	assert(nr_records == 23 && trans_ux_priority(tasks + 7) == 0x43);
	for (int i = 11; i <= 32; i++)
		assert(trans_ux_priority(tasks + i) == 0);
	assert(IO(SET_STATE, &state) == 0 && !nr_records && !balance_state && !requested);
	/* The stock HAL turns every feature on. */
	state = 0x7ff;
	assert(IO(SET_STATE, &state) == 0 && enabled == 3 && balance_state == 0x7ff);
	assert(ux_balance_on());
}

static void verify_oneway(void)
{
	struct task_struct *sender = tasks + 7, *leader = tasks + 8, *receiver = tasks + 9;
	struct trans_ux_tag tag = { .pid = 7, .ref = 3, .tags = 0x4000ff,
				    .id = (uintptr_t)"ux_exact_sys_ab" };
	struct trans_ux_tag out = { .pid = 9 };
	u32 state, cookie = 0;
	const u32 uids[] = { 0, 10000, 10999, 110001, 10001, 10998 };

	assert(IO(SET_TARGET, &tag) == 0);
	assert(IO(GET_TAGS, &tag) == 0 && tag.tags == 0x400000);
	expect_wake(2, 7, 0);
	for (int i = 0; i < sizeof(uids) / sizeof(*uids); i++) {
		leader->uid = uids[i];
		cookie = 0;
		ux_oneway(NULL, sender, leader, NULL, &cookie);
		assert(cookie == (i >= 4 ? generation : 0));
	}
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	assert(nr_shares == 1 && IO(GET_TAGS, &out) == 0 && out.tags == 0x10523);
	expect_wake(2, 9, 1);
	receiver->se.sum_exec_runtime = 80000001;
	expect_wake(2, 9, 0);
	receiver->__state = 1;
	ux_dequeue(NULL, NULL, receiver, 1);
	receiver->__state = 0;
	expect_wake(2, 9, 1);
	ux_oneway(NULL, NULL, NULL, receiver, NULL);
	ux_oneway(NULL, NULL, NULL, receiver, NULL);
	assert(!nr_shares && !shares);
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	receiver->start_boottime++;
	expect_wake(2, 9, 0);
	receiver->start_boottime--;
	ux_oneway(NULL, NULL, NULL, receiver, NULL);
	expect_wake(2, 9, 0);

	tag.id = (uintptr_t)"ux_exact_wmshell.main";
	tag.ref = 1;
	tag.tags = 0x500440;
	assert(IO(SET_TARGET, &tag) == 0);
	tag.pid = 6;
	assert(IO(SET_TARGET, &tag) == -EACCES);
	tag.pid = 7;
	assert(IO(GET_TAGS, &tag) == 0 && tag.tags == 0x500443);
	assert(trans_ux_priority(sender) == 0x43);
	tag.tags = 0x400000;
	assert(IO(SET_TARGET, &tag) == 0);
	assert(IO(GET_TAGS, &tag) == 0 && tag.tags == 0x100443);
	cookie = 0;
	ux_oneway(NULL, sender, leader, NULL, &cookie);
	assert(!cookie);

	tag.tags = 0x4000ff;
	assert(IO(SET_PID, &tag) == 0);
	ux_oneway(NULL, sender, leader, NULL, &cookie);
	assert(cookie);
	tag.pid = 8;
	tag.tags = 0x500440;
	assert(IO(SET_PID, &tag) == 0);
	receiver->prio = 99;
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	receiver->prio = 120;
	assert(!nr_shares);
	receiver->flags = PF_EXITING;
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	receiver->flags = 0;
	assert(!nr_shares);
	oom = true;
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	oom = false;
	assert(!nr_shares);
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	assert(IO(GET_TAGS, &out) == 0 && out.tags == 0x110443);
	out.tags = 0x520;
	assert(IO(SET_PID, &out) == 0);
	assert(IO(GET_TAGS, &out) == 0 && out.tags == 0x523);
	ux_oneway(NULL, NULL, NULL, receiver, NULL);
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	assert(!nr_shares && IO(GET_TAGS, &out) == 0 && out.tags == 0x523);
	out.tags = 0;
	assert(IO(SET_PID, &out) == 0);
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	assert(nr_shares == 1);
	state = 1;
	assert(IO(SET_STATE, &state) == 0 && !nr_shares);
	state = 3;
	assert(IO(SET_STATE, &state) == 0);
	ux_oneway(NULL, NULL, leader, receiver, &cookie);
	assert(!nr_shares);
	state = 0;
	assert(IO(SET_STATE, &state) == 0 && !nr_records);
	state = 3;
	assert(IO(SET_STATE, &state) == 0);
}

static u32 sync_begin(int from, int to)
{
	u32 state = 7;

	/* Other consumers own bits 0 to 2. */
	ux_sync_begin(NULL, tasks + from, tasks + to, &state);
	assert((state & 7) == 7);
	return state & ~7U;
}

static u32 read_tags(int pid)
{
	struct trans_ux_tag out = { .pid = pid };

	assert(IO(GET_TAGS, &out) == 0);
	return out.tags;
}

static void set_tags(int pid, u32 tags)
{
	struct trans_ux_tag tag = { .pid = pid, .tags = tags };

	assert(IO(SET_PID, &tag) == 0);
}

/* The HAL tags B after the remote CPU has seen only A running with UX. */
static void verify_late_tag(unsigned int cmd)
{
	struct task_struct *a = tasks + 35, *b = a + 1;
	struct rq *rq = &rqs[0];
	struct trans_ux_tag tag = { .pid = b->pid, .tags = 0x8100420, .ref = 1,
				    .id = (uintptr_t)"ux_exact_wmshell.main" };
	u32 state = 0;

	*rq = (struct rq){ .curr = a, .donor = a, .cfs_tasks = a, .nr_running = 2 };
	ux_cpus[0] = false;
	ux_alone[0] = NULL;
	set_tags(a->pid, 0x100440);
	assert(!ux_cpus[0]);
	rq_locked = true;
	a->queued = b->queued = true;
	ux_enqueue(NULL, rq, a, 0);
	ux_enqueue(NULL, rq, b, 0);
	assert(ux_source(0, 1) && !ux_pick(rq, 1));
	assert(ux_cpus[0] && !ux_source(0, 1));
	rq_locked = false;

	assert(trans_sched_ioctl(NULL, cmd, (unsigned long)&tag) == -EOPNOTSUPP);
	assert(!ux_source(0, 1));
	tag.tags = TRANS_ABINDER_SET;
	assert(!trans_sched_ioctl(NULL, cmd, (unsigned long)&tag));
	assert(!trans_ux_priority(b) && !ux_source(0, 1));
	tag.tags = TRANS_ABINDER;
	assert(!trans_sched_ioctl(NULL, cmd, (unsigned long)&tag));
	assert(!ux_source(0, 1));
	tag.tags = 0x500440;
	assert(!trans_sched_ioctl(NULL, cmd, (unsigned long)&tag));
	assert(!rq_locked && trans_ux_priority(b) == 0x43);
	assert(ux_cpus[0] && ux_source(0, 1));
	rq_locked = true;
	assert(ux_pick(rq, 1) == b);
	rq_locked = false;
	a->queued = b->queued = false;
	assert(!IO(SET_STATE, &state) && !nr_records);
	state = 0x7ff;
	assert(!IO(SET_STATE, &state));
}

/* A and B wait behind ordinary work once C runs. No task is enqueued again. */
static void queue_pair(struct task_struct *a, struct task_struct *b)
{
	rqs[0] = (struct rq){ .curr = a, .donor = a, .cfs_tasks = a, .nr_running = 2 };
	ux_cpus[0] = false;
	ux_alone[0] = NULL;
	a->queued = b->queued = true;
	rq_locked = true;
	ux_enqueue(NULL, &rqs[0], a, 0);
	ux_enqueue(NULL, &rqs[0], b, 0);
	rq_locked = false;
}

static bool can_pull(struct task_struct *p)
{
	/* As ux_sources() and ux_source() filter CPUs. */
	bool found = ux_cpus[0] && ux_source(0, 1);

	rq_locked = true;
	found = found && ux_pick(&rqs[0], 1) == p;
	rq_locked = false;
	return found;
}

/* A Binder receiver gets its share while it runs and is preempted later. */
static bool late_binder(bool oneway)
{
	struct task_struct *a = tasks + 35, *b = a + 1;
	u32 state = 0, cookie = generation;
	bool found;

	set_tags(40, 0x500440);
	queue_pair(a, b);
	assert(!ux_cpus[0]);
	if (oneway)
		ux_oneway(NULL, NULL, tasks + 40, a, &cookie);
	else
		ux_sync_begin(NULL, tasks + 40, a, &state);
	assert(nr_shares == 1 && trans_ux_priority(a));
	rqs[0].curr = rqs[0].donor = b;
	found = can_pull(a);
	if (oneway)
		ux_oneway(NULL, NULL, NULL, a, NULL);
	else
		ux_sync_end(NULL, a, state);
	set_tags(40, 0);
	set_tags(40, 0);
	assert(!nr_shares);
	return found;
}

/* B waits with a tag while the pulls are off, then either switch turns on. */
static bool late_enable(bool hal)
{
	struct task_struct *a = tasks + 35, *b = a + 1;
	u32 off = 0x5ff, on = 0x7ff;
	bool found;

	set_tags(36, 0x500440);
	assert(!(hal ? IO(SET_STATE, &off) : balance_set("0", NULL)));
	assert(!ux_balance_on());
	queue_pair(a, b);
	assert(!ux_cpus[0]);
	assert(!(hal ? IO(SET_STATE, &on) : balance_set("1", NULL)));
	assert(ux_balance_on() && !rq_locked);
	found = can_pull(b);
	/* The HAL repeats the request. That must not drop a valid hint. */
	set_tags(36, 0);
	assert(!can_pull(b) && !ux_cpus[0]);
	assert(!IO(SET_STATE, &on) && !balance_set("1", NULL) && !ux_cpus[0]);
	return found;
}

/* B waits over its budget until the HAL extends it for a scene. */
static bool late_scene(void)
{
	struct task_struct *a = tasks + 35, *b = a + 1;
	u32 touch = 4, clear = 0x80000004;
	bool found;

	set_tags(36, 0x500440);
	b->se.sum_exec_runtime += 64000001;
	queue_pair(a, b);
	assert(!trans_ux_priority(b) && !ux_cpus[0]);
	assert(!IO(SET_SCENE, &touch) && trans_ux_priority(b));
	found = can_pull(b);
	assert(!IO(SET_SCENE, &clear));
	b->se.sum_exec_runtime = 0;
	set_tags(36, 0);
	return found;
}

static bool verify_late(void)
{
	static const char *const names[] = {
		"binder sync", "binder oneway", "HAL state", "balance switch", "scene",
	};
	bool found[] = {
		late_binder(false), late_binder(true), late_enable(true), late_enable(false),
		late_scene(),
	};
	bool ok = true;

	tasks[35].queued = tasks[36].queued = false;
	for (int i = 0; i < sizeof(found) / sizeof(*found); i++) {
		printf("late %s: %s\n", names[i], found[i] ? "found" : "MISSED");
		ok &= found[i];
	}
	return ok;
}

static void verify_sync(void)
{
	struct task_struct *a = tasks + 40, *b = tasks + 41, *c = tasks + 42;
	u32 state = 1, sa, sb, value, cookie;

	/* Nothing to pass on. */
	assert(!sync_begin(40, 41) && !nr_shares);
	set_tags(40, 0x500440);
	assert(IO(SET_STATE, &state) == 0);
	assert(!sync_begin(40, 41));
	state = 3;
	assert(IO(SET_STATE, &state) == 0);

	/* A to B to C. Drop the sender marker. The outer tag survives. */
	sa = sync_begin(40, 41);
	assert(sa == MTK_BINDER_UX && read_tags(41) == 0x110443);
	expect_wake(2, 41, 1);
	expect_wake(41, 2, 2);
	sb = sync_begin(41, 42);
	assert(sb && read_tags(42) == 0x110443 && nr_shares == 2);
	/* C calls back into B. The nested transaction owns nothing. */
	value = sync_begin(42, 41);
	assert(!value);
	ux_sync_end(NULL, b, 7);
	assert(read_tags(41) == 0x110443);
	ux_sync_end(NULL, c, sb);
	assert(!read_tags(42) && read_tags(41) == 0x110443);
	/* Budget: expired, then recharged by sleeping. Still owned once. */
	b->se.sum_exec_runtime += 64000001;
	expect_wake(2, 41, 0);
	assert(!sync_begin(40, 41) && !sync_begin(41, 42));
	b->__state = 1;
	ux_dequeue(NULL, NULL, b, 1);
	b->__state = 0;
	expect_wake(2, 41, 1);
	ux_sync_end(NULL, b, sa);
	ux_sync_end(NULL, b, sa);
	assert(!nr_shares && !shares && !read_tags(41));

	/* Three hops at most. */
	for (int i = 40; i < 44; i++)
		assert(!!sync_begin(i, i + 1) == (i < 43));
	assert(nr_shares == 3);
	for (int i = 41; i < 44; i++)
		ux_sync_end(NULL, tasks + i, MTK_BINDER_UX);
	assert(!nr_shares);

	/* An explicit tag wins before and during the call. */
	set_tags(41, 0x520);
	assert(!sync_begin(40, 41));
	set_tags(41, 0);
	sa = sync_begin(40, 41);
	set_tags(41, 0x520);
	assert(sa && read_tags(41) == 0x523);
	ux_sync_end(NULL, b, sa);
	assert(read_tags(41) == 0x523 && !nr_shares);
	set_tags(41, 0);

	/* The sender loses its tag. The receiver keeps its own until the end. */
	sa = sync_begin(40, 41);
	set_tags(40, 0x400000);
	set_tags(40, 0);
	assert(!trans_ux_priority(a) && trans_ux_priority(b) == 0x43);
	ux_sync_end(NULL, b, sa);
	set_tags(40, 0x500440);

	/* Thread exit clears the share before the unwind returns the state. */
	sa = sync_begin(40, 41);
	ux_oneway(NULL, NULL, NULL, b, NULL);
	assert(!nr_shares);
	ux_sync_end(NULL, b, sa);
	/* A recycled task never sees an old share. */
	sa = sync_begin(40, 41);
	b->start_boottime++;
	assert(!trans_ux_priority(b));
	b->start_boottime--;
	ux_sync_end(NULL, b, sa);
	assert(!nr_shares);

	/* Disabling drops the share. The late release must not take a new one. */
	sa = sync_begin(40, 41);
	state = 1;
	assert(IO(SET_STATE, &state) == 0 && !nr_shares);
	state = 3;
	assert(IO(SET_STATE, &state) == 0);
	ux_sync_end(NULL, b, sa);
	assert(!nr_shares);

	b->flags = PF_EXITING;
	assert(!sync_begin(40, 41));
	b->flags = 0;
	oom = true;
	assert(!sync_begin(40, 41));
	oom = false;
	/* A one-way share stays with the one-way call. */
	cookie = generation;
	ux_oneway(NULL, NULL, tasks + 43, b, &cookie);
	assert(nr_shares == 1 && !sync_begin(40, 41));
	ux_sync_end(NULL, b, 0);
	assert(nr_shares == 1);
	ux_oneway(NULL, NULL, NULL, b, NULL);

	/* An RT caller lends the fallback to an untagged fair thread only. */
	state = 0;
	assert(IO(SET_STATE, &state) == 0 && !nr_records);
	state = 3;
	assert(IO(SET_STATE, &state) == 0);
	a->prio = 97;
	sa = sync_begin(40, 41);
	assert(sa && read_tags(41) == 0x10523);
	ux_sync_end(NULL, b, sa);
	b->prio = 98;
	assert(!sync_begin(40, 41));
	a->prio = b->prio = 120;
	assert(!nr_shares && !shares);
}

/* A reply or one-way completion can miss its callback during unload. */
static bool sync_removed, oneway_removed;

#define __exit
#define misc_deregister(...) ((void)0)
#define unregister_trace_android_vh_rust_binder_inherit_priority(...) ((void)0)
#define unregister_trace_android_vh_rust_binder_release_priority(...) \
	(sync_removed = !trans_ux_priority(&tasks[41]))
#define unregister_trace_android_vh_rust_binder_oneway(...) \
	(oneway_removed = !trans_ux_priority(&tasks[9]))
#define synchronize_srcu(...) ((void)0)
#define trans_balance_detach(...) trans_balance_request(0)
#define RCU_INIT_POINTER(...) ((void)0)
#define synchronize_rcu() ((void)0)
#define rcu_barrier() ((void)0)
#include "exit.inc"

static void verify_exit(void)
{
	u32 state = 0x7ff, cookie = 0;

	assert(IO(SET_STATE, &state) == 0);
	set_tags(40, 0x500440);
	assert(sync_begin(40, 41));
	tasks[8].uid = 10001;
	ux_oneway(NULL, &tasks[40], &tasks[8], NULL, &cookie);
	ux_oneway(NULL, NULL, &tasks[8], &tasks[9], &cookie);
	assert(trans_ux_priority(&tasks[41]) && trans_ux_priority(&tasks[9]));
	trans_sched_exit();
	assert(sync_removed && oneway_removed);
	assert(!nr_records && !nr_shares && !balance_state && !requested);
}

int main(int argc, char **argv)
{
	char info[260] = {};
	u32 state = 0x7ff, value = 0;
	struct trans_ux_tag tag = { .pid = 1,
				    .tags = 0x100420,
				    .ref = 1,
				    .id = (uintptr_t)"ux_exact_android.ui" };
	struct trans_ux_priority cvt = { 1, 2 };
	struct trans_ux_info request = { .pid = 1,
					 .size = 260,
					 .buffer = (uintptr_t)info };
	for (int i = 1; i < 520; i++) {
		tasks[i] = (struct task_struct){ .thread_pid = pids + i,
						 .start_boottime = i,
						 .prio = 120,
						 .pid = i,
						 .tgid = i };
		pids[i].task = tasks + i;
	}
	uid = 2000;
	assert(IO(SET_STATE, &state) == -EPERM);
	uid = 0;
	assert(IO(SET_STATE, &state) == 0);
	assert(IO(GET_STATE, &value) == 0 && value == 3);
	replay_targets();
	if (!verify_late())
		return 1;
	if (argc == 2 && !strcmp(argv[1], "--late-tag")) {
		verify_late_tag(TRANS_SCHED_SET_TARGET);
		verify_late_tag(TRANS_SCHED_SET_PID);
		puts("late SET_TARGET and SET_PID passed without re-enqueue");
	}
	verify_oneway();
	verify_sync();
	assert(IO(GET_STATE, NULL) == -EFAULT);
	assert(IO(SET_PID, NULL) == -EFAULT);
	assert(trans_sched_ioctl(NULL, 0, 0) == -ENOTTY);
	oom = true;
	assert(IO(SET_TARGET, &tag) == -ENOMEM);
	oom = false;
	assert(IO(SET_TARGET, &tag) == 0);
	tag.pid = 2;
	assert(IO(SET_TARGET, &tag) == -EACCES);
	tag.pid = 1;
	assert(IO(GET_TAGS, &tag) == 0 && tag.tags == 0x100423);
	assert(IO(CONVERT, &cvt) == 0);
	assert(IO(GET_TAGS, &tag) == 0 && tag.tags == 0x100424);
	memset(info, 0xcc, sizeof(info));
	assert(IO(GET_INFO, &request) == 0 &&
	       strstr(info, "run_limit=64000000") &&
	       (unsigned char)info[256] == 0xcc);
	request.buffer = 0;
	assert(IO(GET_INFO, &request) == -EFAULT);
	expect_wake(2, 1, 1);
	expect_wake(1, 2, 2);
	verify_guards();
	tasks[1].se.sum_exec_runtime = 64000001;
	expect_wake(2, 1, 0);
	ux_dequeue(NULL, NULL, &tasks[1], 0);
	expect_wake(2, 1, 0);
	value = 4;
	assert(IO(SET_SCENE, &value) == 0);
	expect_wake(2, 1, 1);
	value = 0x80000004;
	assert(IO(SET_SCENE, &value) == 0);
	assert(IO(GET_SCENE, &value) == 0 && !value);
	expect_wake(2, 1, 0);
	tasks[1].__state = 1;
	ux_dequeue(NULL, NULL, &tasks[1], 1);
	tasks[1].__state = 0;
	expect_wake(2, 1, 1);
	tag.tags = 0x4000ff;
	assert(IO(SET_PID, &tag) == 0);
	assert(IO(GET_TAGS, &tag) == 0 && tag.tags == 0x500424);
	tag.tags = 0x400000;
	assert(IO(SET_PID, &tag) == 0);
	assert(IO(GET_TAGS, &tag) == 0 && tag.tags == 0x100424);
	tag.tags = 0x8100420;
	assert(IO(SET_PID, &tag) == -EOPNOTSUPP);
	tag.tags = 0x510;
	assert(IO(SET_PID, &tag) == 0);
	tag.tags = 0;
	assert(IO(SET_PID, &tag) == 0);
	assert(IO(GET_TAGS, &tag) == 0 && tag.tags == 0x513);
	tasks[1].start_boottime++;
	expect_wake(2, 1, 0);
	assert(IO(DUMP, NULL) == 0 && nr_records == 0);
	tag.pid = 999999;
	assert(IO(SET_PID, &tag) == -ESRCH);
	tag.tags = 0x520;
	for (int i = 1; i <= 512; i++) {
		tag.pid = i;
		assert(IO(SET_PID, &tag) == 0);
	}
	tag.pid = 513;
	assert(IO(SET_PID, &tag) == -ENOSPC);
	pids[1].task = NULL;
	assert(IO(SET_PID, &tag) == 0);
	state = 0;
	assert(IO(SET_STATE, &state) == 0 && !nr_records && !records);
	assert(IO(SET_PID, &tag) == -EAGAIN);
	verify_exit();
	for (int i = 1; i < 520; i++)
		assert(pids[i].refs == 0 && tasks[i].refs == 0);
	assert(!locked);
	puts("10 ioctl, one-way and synchronous Binder, wakeup, proxy, PID reuse and cleanup passed");
}
