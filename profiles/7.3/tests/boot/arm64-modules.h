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
	/* Let deferred work and probes run before the shutdown callbacks. */
	sleep(5);
}

#endif
