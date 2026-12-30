// SPDX-License-Identifier: GPL-2.0-only
/* Guest init. Plays the HAL and reloads the module while calls are running. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "trans_sched_abi.h"

static void die(const char *what)
{
	printf("GAGAL: %s: %s\n", what, strerror(errno));
	reboot(RB_AUTOBOOT);
}

static void load(const char *path)
{
	int fd = open(path, O_RDONLY);

	if (fd < 0 || syscall(SYS_finit_module, fd, "", 0))
		die(path);
	close(fd);
}

static int read2(const char *path, const char *format, int *a, int *b)
{
	FILE *f = fopen(path, "r");
	int n;

	*a = *b = 0;
	if (!f)
		return 0;
	n = fscanf(f, format, a, b);
	fclose(f);
	return n == 2;
}

static void put(const char *path, const char *text)
{
	FILE *f = fopen(path, "w");

	if (!f || fputs(text, f) < 0 || fclose(f))
		die(path);
}

#define PARAM "/sys/module/trans_sched/parameters/"

/* Compare the wait of one UX task with the pulls off and on. */
static void measure(void)
{
	struct trans_ux_tag tag = { .tags = 0x100440, .id = (unsigned long)"plain" };
	int fd = open("/dev/trans_sched", O_RDWR), avg, max, idle, tick, plain, pulled;
	long naps, locks, moved;
	__u32 v = 0x7ff;
	FILE *f;

	if (fd < 0 || !read2("/proc/ux_waiter", "%d %d", &tag.pid, &plain) ||
	    ioctl(fd, TRANS_SCHED_SET_STATE, &v) || ioctl(fd, TRANS_SCHED_SET_PID, &tag))
		die("ukur");
	for (int i = 0; i < 4; i++) {
		put(PARAM "balance", i & 1 ? "1" : "0");
		if (!read2("/proc/ux_wait", "%d %d", &avg, &max) ||
		    !read2(PARAM "pulled", "newidle=%d tick=%d", &idle, &tick))
			die("ukur");
		printf("tunggu balance=%d avg_us=%d max_us=%d newidle=%d tick=%d\n",
		       i & 1, avg, max, idle, tick);
	}
	/* The last round left the pulls on. */
	f = fopen("/proc/ux_alone", "r");
	if (!f || fscanf(f, "%ld %ld %ld", &naps, &locks, &moved) != 3)
		die("sendirian");
	fclose(f);
	printf("sendirian idle=%ld kunci=%ld pindah=%ld\n", naps, locks, moved);

	/* Move the tag to the Binder sender. Only pulls by the module count. */
	tag.tags = 0;
	if (ioctl(fd, TRANS_SCHED_SET_PID, &tag))
		die("lepas tag");
	tag.pid = plain;
	tag.tags = 0x100440;
	if (ioctl(fd, TRANS_SCHED_SET_PID, &tag) ||
	    !read2(PARAM "pulled", "newidle=%d tick=%d", &idle, &tick))
		die("tag pengirim");
	pulled = idle + tick;
	f = fopen("/proc/ux_borrow", "r");
	if (!f || fscanf(f, "%ld %ld %ld", &naps, &locks, &moved) != 3 ||
	    !read2(PARAM "pulled", "newidle=%d tick=%d", &idle, &tick))
		die("binder");
	fclose(f);
	printf("binder pindah=%ld ditarik=%d\n", moved, idle + tick - pulled);
	tag.tags = 0;
	if (ioctl(fd, TRANS_SCHED_SET_PID, &tag))
		die("lepas pengirim");
	close(fd);
}

/* Plain tags dominate so that shares appear. Mode changes stay rare. */
static void hal(int seed, time_t end)
{
	static const __u32 tags[] = { 0x500440, 0x520, 0x100440, 0x4000ff, 0x400000, 0 };
	char info[256];

	srand(seed);
	while (time(NULL) < end) {
		int fd = open("/dev/trans_sched", O_RDWR), pid[4] = { 0 };
		FILE *f = fopen("/proc/ux_race", "r");

		if (f) {
			if (fscanf(f, "%d %d %d %d", pid, pid + 1, pid + 2, pid + 3) != 4)
				pid[0] = 0;
			fclose(f);
		}
		for (int i = 0; fd >= 0 && i < 40; i++) {
			struct trans_ux_tag tag = {
				.pid = pid[rand() % 4], .tags = tags[rand() % 6], .ref = 2,
				.id = (unsigned long)(rand() % 2 ? "ux_exact_a" : "plain"),
			};
			struct trans_ux_info q = {
				.pid = tag.pid, .size = sizeof(info), .buffer = (unsigned long)info,
			};
			__u32 v = rand() % 2;

			ioctl(fd, rand() % 2 ? TRANS_SCHED_SET_PID : TRANS_SCHED_SET_TARGET, &tag);
			ioctl(fd, TRANS_SCHED_GET_TAGS, &tag);
			ioctl(fd, TRANS_SCHED_GET_INFO, &q);
			if (!(rand() % 60))
				ioctl(fd, TRANS_SCHED_SET_STATE, &v);
			v = 0x7ff;	/* As the stock HAL does. */
			ioctl(fd, TRANS_SCHED_SET_STATE, &v);
			v = rand() % 2 ? 1 : 0x80000001;
			ioctl(fd, TRANS_SCHED_SET_SCENE, &v);
			if (!(rand() % 30))
				ioctl(fd, TRANS_SCHED_DUMP);
		}
		if (fd >= 0)
			close(fd);
		usleep(1000);
	}
	_exit(0);
}

int main(void)
{
	const char *seconds = getenv("detik");
	int reload = 0, idle, tick, pulls[2] = { 0 };
	char line[256];
	time_t end;
	FILE *f;

	setvbuf(stdout, NULL, _IONBF, 0);
	mount("proc", "/proc", "proc", 0, NULL);
	mkdir("/sys", 0755);
	mount("sys", "/sys", "sysfs", 0, NULL);
	if (access("/dev/null", F_OK))
		mount("dev", "/dev", "devtmpfs", 0, NULL);
	load("/race.ko");
	load("/trans_sched.ko");
	measure();
	f = fopen("/proc/ux_race", "r");
	if (!f || !fgets(line, sizeof(line), f))
		die("beban");
	fclose(f);
	end = time(NULL) + (seconds ? atoi(seconds) : 30);
	for (int i = 0; i < 3; i++)
		if (!fork())
			hal(i + 1, end);
	while (time(NULL) < end) {
		/* Change the switch while the scheduler hooks read it. */
		for (int i = 0; i < 300; i++) {
			put(PARAM "balance", i & 1 ? "1" : "0");
			usleep(100);
		}
		/* Fails with EWOULDBLOCK while a HAL process holds the device. */
		for (int i = 0; i < 400; i++) {
			read2(PARAM "pulled", "newidle=%d tick=%d", &idle, &tick);
			if (!syscall(SYS_delete_module, "trans_sched", O_NONBLOCK)) {
				reload++;
				pulls[0] += idle;
				pulls[1] += tick;
				usleep(5000);
				load("/trans_sched.ko");
				break;
			}
			usleep(300);
		}
	}
	while (wait(NULL) > 0)
		;
	f = fopen("/proc/ux_race", "r");
	while (f && fgets(line, sizeof(line), f))
		if (strchr(line, '='))
			printf("%s", line);
	printf("reload=%d newidle=%d tick=%d\n=== SELESAI\n", reload, pulls[0], pulls[1]);
	reboot(RB_AUTOBOOT);
	return 0;
}
