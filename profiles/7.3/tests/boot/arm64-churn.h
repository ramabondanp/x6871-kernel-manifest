/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X6871_ARM64_CHURN_H
#define X6871_ARM64_CHURN_H

#define CROWD 96

/* Each address space owns per-CPU data, so a crowd adds and drops whole chunks. */
static void mm_crowd(void)
{
	int ready[2], start[2], pids[CROWD], status;
	char byte;

	CHECK(pipe(ready) == 0 && pipe(start) == 0);
	for (int i = 0; i < CROWD; i++) {
		pids[i] = fork();
		CHECK(pids[i] >= 0);
		if (!pids[i]) {
			close(ready[0]);
			close(start[1]);
			CHECK(write(ready[1], "R", 1) == 1);
			CHECK(read(start[0], &byte, 1) == 0);
			_exit(0);
		}
	}
	close(ready[1]);
	close(start[0]);
	for (int i = 0; i < CROWD; i++)
		CHECK(read(ready[0], &byte, 1) == 1 && byte == 'R');
	close(ready[0]);
	close(start[1]);
	for (int i = 0; i < CROWD; i++)
		CHECK(waitpid(pids[i], &status, 0) == pids[i] && status == 0);
}

/* The part of stress around the module cycles, repeated without a reboot. */
static void churn_round(int round)
{
	report("X6871 CHURN round=%d begin\n", round);
	setup_swap();
	swap_workers();
	CHECK(mount("none", "/cg", "cgroup2", 0, NULL) == 0);
	put_value("/cg/cgroup.subtree_control", "+memory");
	oom_limit();
	CHECK(umount2("/cg", 0) == 0);
	CHECK(syscall(__NR_swapoff, "/dev/zram0") == 0);
	unload_zram();
	load("/lib/modules/zsmalloc.ko", "");
	load("/lib/modules/zram.ko", "num_devices=1");
	zram_failure();
	unload_zram();
	binder_ipc();
	load("/kunit.ko", "enable=1");
	load("/input_test.ko", "");
	CHECK(syscall(__NR_delete_module, "input_test", O_NONBLOCK) == 0);
	CHECK(syscall(__NR_delete_module, "kunit", O_NONBLOCK) == 0);
	mm_crowd();
	report("X6871 CHURN round=%d crowd=%d\n", round, CROWD);
}

#endif
