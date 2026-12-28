/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X6871_ARM64_MODULES_H
#define X6871_ARM64_MODULES_H

/* Load every packaged module in the given order. The host checks each result. */
static void load_packaged_modules(void)
{
	static char list[64 * 1024];
	char path[256], *name, *end;
	int fd, size, error;

	fd = open("/modules.list", O_RDONLY);
	CHECK(fd >= 0);
	size = read(fd, list, sizeof(list) - 1);
	close(fd);
	CHECK(size > 0 && size < sizeof(list) - 1);
	for (name = list; *name; name = end + 1) {
		end = strchr(name, '\n');
		CHECK(end);
		*end = 0;
		CHECK(snprintf(path, sizeof(path), "/lib/modules/%s", name) < sizeof(path));
		fd = open(path, O_RDONLY);
		CHECK(fd >= 0);
		report("X6871 MODULE %s begin\n", name);
		error = syscall(__NR_finit_module, fd, "", 0) ? errno : 0;
		report("X6871 MODULE %s errno=%d\n", name, error);
		close(fd);
	}
}

/* Follow Android's first-stage init: replace the root and drop the ramdisk. */
static void switch_root(void)
{
	static const char *const moved[] = { "/dev", "/proc", "/sys" };
	char path[32];

	CHECK(mkdir("/newroot", 0755) == 0);
	CHECK(mount("tmpfs", "/newroot", "tmpfs", 0, NULL) == 0);
	for (int i = 0; i < 3; i++) {
		snprintf(path, sizeof(path), "/newroot%s", moved[i]);
		CHECK(mkdir(path, 0755) == 0);
		CHECK(mount(moved[i], path, NULL, MS_MOVE, NULL) == 0);
	}
	CHECK(mkdir("/newroot/vendor", 0755) == 0);
	CHECK(mkdir("/newroot/vendor/firmware", 0755) == 0);
	CHECK(unlink("/lib/modules/single_boot_post_vendor.load") == 0);
	CHECK(chdir("/newroot") == 0);
	CHECK(mount("/newroot", "/", NULL, MS_MOVE, NULL) == 0);
	CHECK(chroot(".") == 0 && chdir("/") == 0);
	CHECK(access("/lib/modules", F_OK) == -1 && errno == ENOENT);
}

/* Replace only the list in the guest's rootfs. The Image stays untouched. */
static void replace_list(const char *from, const char *to)
{
	static char data[64 * 1024];
	int fd = open(from, O_RDONLY);
	int size;

	CHECK(fd >= 0);
	size = read(fd, data, sizeof(data));
	close(fd);
	CHECK(size > 0 && size < sizeof(data));
	fd = open(to, O_WRONLY | O_TRUNC);
	CHECK(fd >= 0 && write(fd, data, size) == size);
	close(fd);
}

/* Run the real two-phase loader. The host checks its messages and their order. */
static void single_boot_loader(void)
{
	static char record[16 * 1024];
	int log, size;

	replace_list("/batch.list", "/lib/modules/single_boot_batch.load");
	replace_list("/late.list", "/lib/modules/single_boot_post_vendor.load");
	log = open("/dev/kmsg", O_RDONLY | O_NONBLOCK);
	CHECK(log >= 0 && lseek(log, 0, SEEK_END) == 0);
	load("/lib/modules/single_boot_dlkm.ko", "");
	switch_root();
	/* A firmware directory on tmpfs must not start phase 2, even after 2 seconds. */
	sleep(4);
	report("X6871 VENDOR mount\n");
	CHECK(mount("none", "/vendor/firmware", "cgroup2", 0, NULL) == 0);
	for (int i = 0; i < 1200; i++) {
		while ((size = read(log, record, sizeof(record) - 1)) > 0 ||
		       (size < 0 && errno == EPIPE)) {
			if (size < 0)
				continue; /* Overwritten records. */
			record[size] = 0;
			if (strstr(record, "single_boot_modload: stage2 done:"))
				return;
		}
		CHECK(errno == EAGAIN);
		msleep(50);
	}
	CHECK(!"stage2 done");
}

#endif
