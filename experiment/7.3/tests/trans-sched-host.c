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
	int prio, flags, pid, tgid, __state, refs;
	bool blocked;
	struct sched_entity se;
};
static struct pid pids[520];
static struct task_struct tasks[520];
struct rcu_head {
	int dummy;
};
struct rq {
	struct task_struct *donor;
};
struct file;
struct hlist_node {
	struct ux_record *next;
};

static unsigned int uid;
static bool locked, oom;
#define PF_EXITING 4
#define TASK_RUNNING 0
#define TASK_COMM_LEN 16
#define PIDTYPE_PID 0
#define __user
#define DEFINE_HASHTABLE(name, bits) struct ux_record *name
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
#define hash_add_rcu(tab, n, key)  \
	do {                       \
		(n)->next = (tab); \
		(tab) = rec;       \
	} while (0)
#define hash_del_rcu(n)                          \
	do {                                     \
		struct ux_record **i = &records; \
		while (*i != rec)                \
			i = &(*i)->node.next;    \
		*i = rec->node.next;             \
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

#include "ux.inc"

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

int main(void)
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
	assert(IO(GET_STATE, &value) == 0 && value == 1);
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
	assert(IO(SET_PID, &tag) == -EOPNOTSUPP);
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
	for (int i = 1; i < 520; i++)
		assert(pids[i].refs == 0 && tasks[i].refs == 0);
	assert(!locked);
	puts("10 ioctl, wakeup, proxy, PID reuse and cleanup passed");
}
