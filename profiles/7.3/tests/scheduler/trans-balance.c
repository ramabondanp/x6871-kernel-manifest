// SPDX-License-Identifier: GPL-2.0-only
/* Uji keputusan dan hitung pembacaan prioritas pada antrean tiruan. */
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>

typedef unsigned char u8;

struct task_struct {
	struct { bool sched_delayed; } se;
	u8 prio;
	bool pinned, blocked;
};

struct rq {
	int cpu;
	unsigned int nr_running;
	struct task_struct *curr, *donor;
	struct task_struct cfs_tasks[8];
};

static bool ux_cpus[2], enabled = true;
static struct task_struct *ux_alone[2];
static struct rq rqs[2];
static int reads;

#define READ_ONCE(x) (x)
#define WRITE_ONCE(x, v) ((x) = (v))
#define per_cpu(var, cpu) ((var)[cpu])
#define cpu_rq(cpu) (&rqs[cpu])
#define arch_scale_cpu_capacity(cpu) ((cpu) ? 1024 : 512)
#define cpu_of(rq) ((rq)->cpu)
#define cpumask_set_cpu(cpu, mask) ((*(mask))[cpu] = true)
#define cpumask_clear_cpu(cpu, mask) ((*(mask))[cpu] = false)
#define cpumask_test_cpu(cpu, mask) ((*(mask))[cpu])
#define lockdep_assert_rq_held(rq) ((void)(rq))
#define ux_balance_on() enabled
#define is_migration_disabled(p) ((p)->pinned)
#define mtk_can_migrate_task(p, dst) ((dst) == 1 && !(p)->blocked)
#define list_for_each_entry_reverse(p, head, ...) \
	for (p = *(head) + sizeof(*(head)) / sizeof(*p); p > *(head) && (--p, 1); )

static u8 trans_ux_priority(struct task_struct *p)
{
	reads++;
	return p->prio;
}

#include "balance.inc"

#ifdef COMPARE
/* Enam keadaan per calon, dua pilihan donor dan empat kombinasi tag. */
static void compare_picks(struct rq *rq)
{
	struct task_struct *q = rq->cfs_tasks;
	int before[2] = {}, after[2] = {}, cases = 0;
	int combinations = 2 * 4;

	for (int j = 2; j < 8; j++)
		combinations *= 6;

	for (int i = 0; i < combinations; i++) {
		int code = i;

		rq->donor = &q[code & 1];
		q[0].prio = (code >> 1) & 1;
		q[1].prio = (code >> 2) & 1;
		code >>= 3;
		for (int j = 2; j < 8; j++, code /= 6) {
			int kind = code % 6;

			q[j].prio = kind < 3 ? kind : 3;
			q[j].pinned = kind == 3;
			q[j].blocked = kind == 4;
			q[j].se.sched_delayed = kind == 5;
		}
		for (int local = 0; local <= 1; local++) {
			int dst = local ? -1 : 1;
			struct task_struct *old, *now;
			bool marked;
			int cost;

			ux_cpus[1] = true;
			reads = 0;
			old = old_pick(rq, dst);
			marked = ux_cpus[1];
			cost = reads;
			ux_cpus[1] = true;
			reads = 0;
			now = ux_pick(rq, dst);
			assert(ux_cpus[1] == marked && reads <= cost);
			assert(local ? !!old == !!now : old == now);
			before[local] += cost;
			after[local] += reads;
			cases++;
		}
	}
	printf("kasus=%d migrasi=%d->%d lokal=%d->%d\n",
	       cases, before[0], after[0], before[1], after[1]);
}
#endif

/* Pemindai jauh hanya mengunci bila ada tugas UX yang mungkin mengantre. */
static void check_alone(void)
{
	struct rq *rq = &rqs[0];
	struct task_struct *q = rq->cfs_tasks;

	rq->nr_running = 3;
	rq->curr = rq->donor = &q[0];
	q[0].prio = 0x40;
	ux_enqueue(NULL, rq, &q[0], 0);
	assert(ux_cpus[0] && ux_source(0, 1));
	assert(!ux_pick(rq, 1) && ux_cpus[0]);
	assert(!ux_source(0, 1));

	/* Enqueue biasa tidak membuka pemindaian. Enqueue UX membukanya. */
	ux_enqueue(NULL, rq, &q[1], 0);
	assert(!ux_source(0, 1));
	q[2].prio = 0x40;
	ux_enqueue(NULL, rq, &q[2], 0);
	assert(ux_source(0, 1) && ux_pick(rq, 1) == &q[2] && ux_source(0, 1));

	/* Tugas yang tergeser tanpa enqueue tetap ditemukan. */
	q[2].prio = 0;
	assert(!ux_pick(rq, 1) && !ux_source(0, 1));
	rq->curr = rq->donor = &q[1];
	assert(ux_source(0, 1) && ux_pick(rq, 1) == &q[0]);

	/* Donor yang berbeda tidak dicatat. */
	rq->curr = &q[1];
	rq->donor = &q[0];
	ux_alone[0] = NULL;
	assert(!ux_pick(rq, 1) && ux_cpus[0] && ux_source(0, 1));
	puts("ux_sendirian=dilewati tergeser=ditemukan");
}

int main(void)
{
	struct rq rq = { .cpu = 1 };
	struct task_struct *q = rq.cfs_tasks;
	int enqueue, local, remote, empty;

	rq.curr = rq.donor = &q[0];
	q[7].prio = 0x10;
	enabled = false;
	ux_enqueue(NULL, &rq, &q[7], 0);
	assert(!ux_cpus[1] && !reads);
	ux_cpus[0] = true;
	enabled = true;
	for (int i = 7; i >= 0; i--)
		ux_enqueue(NULL, &rq, &q[i], 0);
	assert(ux_cpus[1]);
	enqueue = reads;

	/* Tugas lokal cukup diketahui ada. Tujuan lain perlu prioritas terbaik. */
	q[6].prio = q[5].prio = 0x40;
	q[4].prio = q[3].prio = q[2].prio = 0x80;
	q[4].pinned = true;
	q[3].blocked = true;
	q[2].se.sched_delayed = true;
	reads = 0;
	assert(ux_pick(&rq, -1) && ux_cpus[1]);
	local = reads;
	reads = 0;
	assert(ux_pick(&rq, 1) == &q[6] && ux_cpus[1]);
	remote = reads;

	q[7].prio = q[6].prio = q[5].prio = 0;
	assert(!ux_pick(&rq, 1) && ux_cpus[1]);
	assert(ux_pick(&rq, -1) && ux_cpus[1]);
	q[4].prio = q[3].prio = 0;
	rq.donor = &q[1];
	q[1].prio = 0x10;
	assert(!ux_pick(&rq, 1) && ux_cpus[1]);
	q[1].prio = 0;
	rq.donor = rq.curr;
	q[0].prio = 0x10;
	assert(!ux_pick(&rq, 1) && ux_cpus[1]);
	q[0].prio = 0;
	reads = 0;
	assert(!ux_pick(&rq, 1) && !ux_cpus[1]);
	empty = reads;
	assert(ux_cpus[0]);

	printf("enqueue=%d lokal=%d migrasi=%d tanpa_ux=%d\n", enqueue, local, remote, empty);
	check_alone();
#ifdef COMPARE
	compare_picks(&rq);
#endif
	return !(enqueue == 1 && local == 1 && remote <= 6 && empty <= 7);
}
