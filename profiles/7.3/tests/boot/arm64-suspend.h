/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X6871_ARM64_SUSPEND_H
#define X6871_ARM64_SUSPEND_H

static void check_rtc_irq(void)
{
	long irq = counter("/sys/power/pm_wakeup_irq", "");
	char path[80], actions[64];
	int fd, len;

	CHECK(irq > 0);
	snprintf(path, sizeof(path), "/sys/kernel/irq/%ld/actions", irq);
	fd = open(path, O_RDONLY);
	CHECK(fd >= 0);
	len = read(fd, actions, sizeof(actions) - 1);
	close(fd);
	CHECK(len > 0);
	actions[len] = 0;
	CHECK(!strcmp(actions, "rtc-pl031\n"));
}

static void suspend_round(int round)
{
	const char *success = "/sys/power/suspend_stats/success";
	const char *fail = "/sys/power/suspend_stats/fail";
	const char *alarm = "/sys/class/rtc/rtc0/wakealarm";
	const char *clock = "/sys/class/rtc/rtc0/since_epoch";
	long passed = counter(success, ""), failed = counter(fail, "");
	long before = counter(clock, ""), target;

	put_value(alarm, "+3");
	target = counter(alarm, "");
	CHECK(target >= before + 3);
	report("X6871 SUSPEND round=%d armed\n", round);
	put_value("/sys/power/state", "freeze");
	/* A successful write alone does not identify an early/spurious wake. */
	CHECK(counter(success, "") == passed + 1 && counter(fail, "") == failed);
	CHECK(counter(clock, "") >= target);
	check_rtc_irq();
	report("X6871 RESUME round=%d wake=rtc-pl031 success=1 fail=0\n", round);
}

#endif
