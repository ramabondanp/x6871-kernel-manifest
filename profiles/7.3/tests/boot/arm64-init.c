// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 for QEMU virt only. Never give the guest a host disk or a shared filesystem. */
#include <nolibc.h>
#include <linux/android/binder.h>

static int kmsg;

/* One printk record per marker, even while KUnit is printing its results. */
static void report(const char *fmt, ...)
{
	char buf[512];
	va_list args;
	int len;

	va_start(args, fmt);
	len = vsnprintf(buf, sizeof(buf), fmt, args);
	va_end(args);
	if (len <= 0 || len >= sizeof(buf) || write(kmsg, buf, len) != len)
		_exit(1);
}

static void shutdown_vm(void)
{
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	_exit(1);
}

#define CHECK(expr) do { \
	if (!(expr)) { \
		report("X6871 FAIL %s:%d errno=%d %s\n", __FILE_NAME__, __LINE__, errno, #expr); \
		if (getpid() != 1) \
			_exit(1); \
		shutdown_vm(); \
	} \
} while (0)

static void load(const char *path, const char *params)
{
	int fd = open(path, O_RDONLY);

	report("X6871 LOAD %s\n", path);
	CHECK(fd >= 0);
	CHECK(syscall(__NR_finit_module, fd, params, 0) == 0);
	close(fd);
}

#define PAGE 4096
#define MIB (1024 * 1024)

#include "arm64-ashmem.h"
#include "arm64-binder.h"
#include "arm64-kselftest.h"
#include "arm64-memory.h"
#include "arm64-modules.h"
#include "arm64-sched.h"
#include "arm64-suspend.h"

static void setup_swap(void)
{
	/* Linux swap v1 header, native endian. Use only the guest's zram0. */
	unsigned char header[PAGE] = {};
	unsigned int fields[] = { 1, 128 * MIB / PAGE - 1, 0 };
	int fd;

	load("/lib/modules/zsmalloc.ko", "");
	load("/lib/modules/zram.ko", "num_devices=1");
	fd = open("/sys/block/zram0/disksize", O_WRONLY);
	CHECK(fd >= 0 && write(fd, "128M", 4) == 4);
	close(fd);
	memcpy(header + 1024, fields, sizeof(fields));
	memcpy(header + PAGE - 10, "SWAPSPACE2", 10);
	fd = open("/dev/zram0", O_RDWR);
	CHECK(fd >= 0 && write(fd, header, PAGE) == PAGE);
	CHECK(fsync(fd) == 0);
	close(fd);
	CHECK(syscall(__NR_swapon, "/dev/zram0", 0) == 0);
}

static void worker(int id)
{
	const int bytes = 8 * MIB;
	unsigned int *p = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
			       MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	struct binder_version version;
	unsigned int commands[] = { BC_ENTER_LOOPER, BC_EXIT_LOOPER };
	int fd;

	CHECK(p != MAP_FAILED);
	for (int i = 0; i < bytes / sizeof(*p); i++)
		p[i] = id ^ i;
	CHECK(syscall(__NR_madvise, p, bytes, MADV_PAGEOUT) == 0);
	for (int i = 0; i < 32; i++) {
		struct binder_write_read wr = {
			.write_size = sizeof(commands),
			.write_buffer = (uintptr_t)commands,
		};

		fd = open("/binderfs/binder", O_RDWR);
		CHECK(fd >= 0);
		CHECK(ioctl(fd, BINDER_VERSION, &version) == 0);
		CHECK(version.protocol_version == BINDER_CURRENT_PROTOCOL_VERSION);
		CHECK(ioctl(fd, BINDER_WRITE_READ, &wr) == 0);
		CHECK(wr.write_consumed == sizeof(commands));
		close(fd);
		CHECK(sched_yield() == 0);
	}
	for (int i = 0; i < bytes / sizeof(*p); i++)
		CHECK(p[i] == (unsigned int)(id ^ i));
	CHECK(munmap(p, bytes) == 0);
}

static void swap_workers(void)
{
	int status;

	for (int i = 0; i < 4; i++) {
		int pid = fork();

		CHECK(pid >= 0);
		if (!pid) {
			worker(i);
			_exit(0);
		}
	}
	for (int i = 0; i < 4; i++)
		CHECK(waitpid(-1, &status, 0) > 0 && status == 0);
}

#include "arm64-churn.h"

static void stress(void)
{
	long pages;
	int fd;

	CHECK(mount("binder", "/binderfs", "binder", 0, NULL) == 0);
	CHECK(mount("tmpfs", "/scratch", "tmpfs", 0, NULL) == 0);
	for (int i = 0; i < 64; i++) {
		int data;

		fd = open("/scratch/test", O_CREAT | O_EXCL | O_RDWR, 0600);
		CHECK(fd >= 0 && unlink("/scratch/test") == 0);
		CHECK(write(fd, &i, sizeof(i)) == sizeof(i));
		CHECK(lseek(fd, 0, SEEK_SET) == 0);
		CHECK(read(fd, &data, sizeof(data)) == sizeof(data) && data == i);
		close(fd);
	}
	CHECK(umount2("/scratch", 0) == 0);
	ashmem_regions();
	setup_swap();
	swap_workers();
	pages = counter("/proc/vmstat", "\npswpout ");
	CHECK(pages > 0);
	report("X6871 SWAP pages=%ld\n", pages);
	memory_limits();
	CHECK(syscall(__NR_swapoff, "/dev/zram0") == 0);
	unload_zram();
	allocation_failure();
	load("/lib/modules/zsmalloc.ko", "");
	load("/lib/modules/zram.ko", "num_devices=1");
	zram_failure();
	report("X6871 FAULT ENOMEM EIO recovered\n");
	unload_zram();
	report("X6871 MODULES cycles=2 busy=2\n");
	binder_ipc();
	CHECK(umount2("/binderfs", 0) == 0);
	load("/kunit.ko", "enable=1");
	load("/input_test.ko", "");
}

int main(int argc, char **argv)
{
	struct utsname u;
	int rounds = 1;

	if (getpid() != 1 || uname(&u) || strcmp(u.machine, "aarch64") || argc < 2)
		return 1;
	kmsg = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
	if (kmsg < 0)
		return 1;
	report("X6871 PID1 %s %s\n", u.machine, u.release);
	if (!strcmp(argv[1], "sched") || !strcmp(argv[1], "suspend") ||
	    !strcmp(argv[1], "churn")) {
		char *end;
		long count;

		CHECK(argc == 3);
		count = strtol(argv[2], &end, 10);
		CHECK(!*end && count > 0 && count <= 256);
		rounds = count;
	} else {
		CHECK(argc == 2);
	}
	if (!strcmp(argv[1], "panic"))
		return 42; /* Negative control: terminating init must panic in the guest. */
	CHECK(mount("devtmpfs", "/dev", "devtmpfs", 0, NULL) == 0);
	CHECK(mount("sysfs", "/sys", "sysfs", 0, NULL) == 0);
	CHECK(mount("proc", "/proc", "proc", 0, NULL) == 0);
	CHECK(access("/lib/modules/single_boot_dlkm.ko", R_OK) == 0);
	if (!strcmp(argv[1], "stress")) {
		stress();
	} else if (!strcmp(argv[1], "kselftest")) {
		rseq_selftests();
	} else if (!strcmp(argv[1], "sched")) {
		for (int i = 1; i <= rounds; i++)
			scheduler_round(i);
	} else if (!strcmp(argv[1], "suspend")) {
		for (int i = 1; i <= rounds; i++)
			suspend_round(i);
	} else if (!strcmp(argv[1], "modules")) {
		load_packaged_modules();
		/* Let deferred work and probes run before the shutdown callbacks. */
		sleep(5);
	} else if (!strcmp(argv[1], "loader")) {
		load_packaged_modules();
		single_boot_loader();
		sleep(5);
	} else if (!strcmp(argv[1], "churn")) {
		CHECK(mount("binder", "/binderfs", "binder", 0, NULL) == 0);
		for (int i = 1; i <= rounds; i++)
			churn_round(i);
		CHECK(umount2("/binderfs", 0) == 0);
	} else {
		CHECK(!strcmp(argv[1], "boot"));
	}
	report("X6871 PASS %s\n", argv[1]);
	shutdown_vm();
}
