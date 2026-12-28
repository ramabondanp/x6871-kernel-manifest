/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X6871_ARM64_SCHED_H
#define X6871_ARM64_SCHED_H

#include <linux/rseq.h>

#define SCHED_WORKERS 6
#define SCHED_HOPS 32

static void pin_cpu(unsigned int target, const volatile struct rseq *area)
{
	unsigned long mask = 1UL << target;
	unsigned int cpu;

	CHECK(syscall(__NR_sched_setaffinity, 0, sizeof(mask), &mask) == 0);
	CHECK(sched_yield() == 0);
	CHECK(syscall(__NR_getcpu, &cpu, NULL, NULL) == 0 && cpu == target);
	CHECK(area->cpu_id == target && area->cpu_id_start == target);
	/* Two possible CPUs on virt. IDs are local to each address space. */
	CHECK(area->mm_cid < 2);
}

static void migrate_worker(int ready, int start)
{
	volatile struct rseq area = {};
	char byte;

	/* Original 32-byte ABI and the AArch64 BRK signature from selftests/rseq. */
	CHECK(syscall(__NR_rseq, &area, 32, 0, 0xd428bc00) == 0);
	pin_cpu(0, &area);
	CHECK(write(ready, "R", 1) == 1);
	close(ready);
	CHECK(read(start, &byte, 1) == 0);
	close(start);
	for (int i = 1; i <= SCHED_HOPS; i++)
		pin_cpu(i & 1, &area);
	_exit(0);
}

static void scheduler_round(int round)
{
	int ready[2], start[2], pids[SCHED_WORKERS], status;
	char byte;

	CHECK(pipe(ready) == 0 && pipe(start) == 0);
	for (int i = 0; i < SCHED_WORKERS; i++) {
		pids[i] = fork();
		CHECK(pids[i] >= 0);
		if (!pids[i]) {
			close(ready[0]);
			close(start[1]);
			migrate_worker(ready[1], start[0]);
		}
	}
	close(ready[1]);
	close(start[0]);
	for (int i = 0; i < SCHED_WORKERS; i++)
		CHECK(read(ready[0], &byte, 1) == 1 && byte == 'R');
	close(ready[0]);
	/* EOF releases all six workers pinned to CPU 0 at the same barrier. */
	close(start[1]);
	for (int i = 0; i < SCHED_WORKERS; i++)
		CHECK(waitpid(pids[i], &status, 0) == pids[i] && status == 0);
	report("X6871 SCHED round=%d workers=%d migrations=%d\n",
	       round, SCHED_WORKERS, SCHED_WORKERS * SCHED_HOPS);
}

#endif
