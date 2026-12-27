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
			v = 3;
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
	int reload = 0;
	char line[256];
	time_t end;
	FILE *f;

	setvbuf(stdout, NULL, _IONBF, 0);
	mount("proc", "/proc", "proc", 0, NULL);
	if (access("/dev/null", F_OK))
		mount("dev", "/dev", "devtmpfs", 0, NULL);
	load("/race.ko");
	load("/trans_sched.ko");
	end = time(NULL) + (seconds ? atoi(seconds) : 30);
	for (int i = 0; i < 3; i++)
		if (!fork())
			hal(i + 1, end);
	while (time(NULL) < end) {
		usleep(700000);
		/* Fails with EWOULDBLOCK while a HAL process holds the device. */
		for (int i = 0; i < 400; i++) {
			if (!syscall(SYS_delete_module, "trans_sched", O_NONBLOCK)) {
				reload++;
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
	printf("reload=%d\n=== SELESAI\n", reload);
	reboot(RB_AUTOBOOT);
	return 0;
}
