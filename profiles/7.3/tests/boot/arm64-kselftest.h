/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X6871_ARM64_KSELFTEST_H
#define X6871_ARM64_KSELFTEST_H

static void run_selftest(char *argv[], const char *name)
{
	/* Let the selftest register rseq itself, as in run_param_test.sh. */
	char *env[] = { "GLIBC_TUNABLES=glibc.pthread.rseq=0", NULL };
	int pid, status;

	report("X6871 KSELFTEST %s begin\n", name);
	pid = fork();
	CHECK(pid >= 0);
	if (!pid)
		CHECK(execve(argv[0], argv, env) == 0);
	CHECK(waitpid(pid, &status, 0) == pid);
	report("X6871 KSELFTEST %s status=%d\n", name, status);
	CHECK(status == 0); /* A skipped test (KSFT_SKIP) also fails the run. */
}

static void rseq_selftests(void)
{
	char *basic[] = { "/basic_test", NULL };
	char *cases[] = { "s", "l", "b", "m", "i", NULL };

	run_selftest(basic, "basic_test");
	for (int i = 0; cases[i]; i++) {
		/* Six threads per CPU, matching the upstream two-CPU workload. */
		char *args[] = { "/param_test_mm_cid", "-T", cases[i], "-t", "12",
				 "-r", "1000", "-y", NULL };

		run_selftest(args, cases[i]);
	}
}

#endif
