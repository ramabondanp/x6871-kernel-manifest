/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X6871_ARM64_MEMORY_H
#define X6871_ARM64_MEMORY_H

#include <sys/prctl.h>
#include <sys/resource.h>

static void put_value(const char *path, const char *value)
{
	int fd = open(path, O_WRONLY);

	CHECK(fd >= 0 && write(fd, value, strlen(value)) == strlen(value));
	close(fd);
}

static long counter(const char *path, const char *key)
{
	char buf[8192], *pos, *end;
	int fd = open(path, O_RDONLY);
	long value;
	int size;

	CHECK(fd >= 0);
	size = read(fd, buf, sizeof(buf) - 1);
	close(fd);
	CHECK(size > 0);
	buf[size] = 0;
	pos = *key ? strstr(buf, key) : buf;
	CHECK(pos);
	pos += strlen(key);
	value = strtol(pos, &end, 0);
	CHECK(end != pos && value >= 0);
	return value;
}

/* Keep the supervisor outside both cgroups, including while their limits apply. */
static void pressure(void)
{
	const int bytes = 28 * MIB;
	volatile unsigned int *p;
	long swap, scans;

	put_value("/cg/reclaim/cgroup.procs", "0");
	p = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	CHECK(p != MAP_FAILED);
	for (int i = 0; i < bytes / PAGE; i++)
		p[i * PAGE / sizeof(*p)] = i + 1;
	swap = counter("/cg/reclaim/memory.swap.current", "");
	scans = counter("/cg/reclaim/memory.stat", "\npgscan ");
	CHECK(swap > 0 && scans > 0);
	CHECK(counter("/cg/reclaim/memory.events.local", "\nmax ") > 0);
	for (int i = 0; i < bytes / PAGE; i++)
		CHECK(p[i * PAGE / sizeof(*p)] == i + 1);
	CHECK(munmap((void *)p, bytes) == 0);
	report("X6871 RECLAIM swap_bytes=%ld pgscan=%ld\n", swap, scans);
}

static void oom_limit(void)
{
	int pid, status;

	CHECK(mkdir("/cg/victim", 0755) == 0);
	put_value("/cg/victim/memory.max", "8M");
	put_value("/cg/victim/memory.swap.max", "0");
	pid = fork();
	CHECK(pid >= 0);
	if (!pid) {
		volatile char *p;

		CHECK(prctl(PR_SET_NAME, (unsigned long)"vm-oom", 0, 0, 0) == 0);
		put_value("/cg/victim/cgroup.procs", "0");
		report("X6871 OOM begin pid=%d\n", getpid());
		p = mmap(NULL, 20 * MIB, PROT_READ | PROT_WRITE,
			 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
		CHECK(p != MAP_FAILED);
		for (int i = 0; i < 20 * MIB; i += PAGE)
			p[i] = 1;
		_exit(2);
	}
	CHECK(waitpid(pid, &status, 0) == pid);
	CHECK(WIFSIGNALED(status) && WTERMSIG(status) == SIGKILL);
	CHECK(counter("/cg/victim/memory.events.local", "\noom_kill ") == 1);
	CHECK(rmdir("/cg/victim") == 0);
	report("X6871 OOM end pid=%d kills=1\n", pid);
}

static void memory_limits(void)
{
	int pid, status;

	CHECK(counter("/sys/kernel/mm/lru_gen/enabled", "") & 1);
	CHECK(mount("none", "/cg", "cgroup2", 0, NULL) == 0);
	put_value("/cg/cgroup.subtree_control", "+memory");
	CHECK(mkdir("/cg/reclaim", 0755) == 0);
	put_value("/cg/reclaim/memory.max", "16M");
	put_value("/cg/reclaim/memory.swap.max", "48M");
	pid = fork();
	CHECK(pid >= 0);
	if (!pid) {
		pressure();
		_exit(0);
	}
	CHECK(waitpid(pid, &status, 0) == pid && status == 0);
	CHECK(counter("/cg/reclaim/memory.events.local", "\noom_kill ") == 0);
	CHECK(rmdir("/cg/reclaim") == 0);
	oom_limit();
	CHECK(umount2("/cg", 0) == 0);
}

static void allocation_failure(void)
{
	struct rlimit saved, limited;
	const int bytes = 32 * MIB;
	void *p;

	CHECK(getrlimit(RLIMIT_AS, &saved) == 0);
	limited = saved;
	limited.rlim_cur = 16 * MIB;
	CHECK(setrlimit(RLIMIT_AS, &limited) == 0);
	p = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	CHECK(p == MAP_FAILED && errno == ENOMEM);
	CHECK(setrlimit(RLIMIT_AS, &saved) == 0);
	p = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	CHECK(p != MAP_FAILED);
	((volatile char *)p)[bytes - 1] = 1;
	CHECK(munmap(p, bytes) == 0);
}

/* Limit a fresh zram device, never the active swap. Bypass the page cache. */
static void zram_failure(void)
{
	static _Alignas(PAGE) unsigned int data[PAGE / 4];
	static _Alignas(PAGE) unsigned int copy[PAGE / 4];
	unsigned int seed = 1;
	int fd;

	put_value("/sys/block/zram0/disksize", "1M");
	fd = open("/dev/zram0", O_RDWR | O_DIRECT);
	CHECK(fd >= 0);
	for (int i = 0; i < PAGE / 4; i++) {
		seed = seed * 1664525U + 1013904223U;
		data[i] = seed;
	}
	CHECK(write(fd, data, PAGE) == PAGE);
	put_value("/sys/block/zram0/mem_limit", "4096");
	CHECK(lseek(fd, 0, SEEK_SET) == 0);
	data[0]++;
	CHECK(write(fd, data, PAGE) == -1 && errno == EIO);
	CHECK(lseek(fd, 0, SEEK_SET) == 0 && read(fd, copy, PAGE) == PAGE);
	data[0]--;
	CHECK(!memcmp(copy, data, PAGE));
	put_value("/sys/block/zram0/mem_limit", "0");
	data[0]++;
	CHECK(lseek(fd, 0, SEEK_SET) == 0 && write(fd, data, PAGE) == PAGE);
	CHECK(lseek(fd, 0, SEEK_SET) == 0 && read(fd, copy, PAGE) == PAGE);
	CHECK(!memcmp(copy, data, PAGE));
	close(fd);
}

static void unload_zram(void)
{
	/* Refuse to unload the live provider. Never force module removal. */
	CHECK(syscall(__NR_delete_module, "zsmalloc", O_NONBLOCK) == -1 && errno == EAGAIN);
	CHECK(syscall(__NR_delete_module, "zram", O_NONBLOCK) == 0);
	CHECK(syscall(__NR_delete_module, "zsmalloc", O_NONBLOCK) == 0);
	CHECK(access("/sys/module/zram", F_OK) == -1 && errno == ENOENT);
	CHECK(access("/sys/module/zsmalloc", F_OK) == -1 && errno == ENOENT);
}

#endif
