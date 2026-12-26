// SPDX-License-Identifier: GPL-2.0-only
/* Klien kecil protokol NoMount 24 untuk uji di dalam VM. */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { CMD_VERSION = 1, CMD_ADD, CMD_DEL, CMD_ADD_UID, CMD_DEL_UID, CMD_CLEAR_ALL, CMD_CLEAR_RULES };

#define MAGIC 0x4E4F4D4F554E54ULL
#define OPAQUE 8
#define PROCESS_KEYRING (-3)

struct payload {
	uint64_t magic;
	uint32_t cmd, uid;
	int32_t status;
	uint32_t arg1, size;
	char buf[4068];
} __attribute__((packed));

struct add_hdr {
	uint32_t flags, uid, uid_end, deny_start, deny_end;
	uint16_t v_len, r_len;
} __attribute__((packed));

struct del_hdr {
	uint32_t uid, uid_end, deny_start, deny_end;
	uint16_t v_len;
} __attribute__((packed));

_Static_assert(sizeof(struct payload) == 4096, "payload harus satu halaman");
static struct payload p __attribute__((aligned(4096)));

static int send_cmd(int cmd)
{
	uint64_t addr = (uintptr_t)&p;

	p.magic = MAGIC;
	p.cmd = cmd;
	p.status = -EIO;
	/* Driver selalu menolak key dengan ECANCELED setelah memproses payload. */
	if (syscall(SYS_add_key, "nomount", "x", &addr, sizeof(addr), PROCESS_KEYRING) >= 0 ||
	    errno != ECANCELED)
		return -errno;
	return p.status;
}

static int add_rule(const char *target, const char *source, int flags, unsigned int uid)
{
	struct add_hdr h = {
		.flags = flags, .uid = uid, .uid_end = uid,
		.v_len = strlen(target), .r_len = source ? strlen(source) : 0,
	};

	memcpy(p.buf, &h, sizeof(h));
	memcpy(p.buf + sizeof(h), target, h.v_len);
	if (source)
		memcpy(p.buf + sizeof(h) + h.v_len, source, h.r_len);
	p.arg1 = 0;
	p.size = sizeof(h) + h.v_len + h.r_len;
	return send_cmd(CMD_ADD);
}

static int del_rule(const char *target)
{
	struct del_hdr h = { .v_len = strlen(target) };

	memcpy(p.buf, &h, sizeof(h));
	memcpy(p.buf + sizeof(h), target, h.v_len);
	p.arg1 = 0;
	p.size = sizeof(h) + h.v_len;
	return send_cmd(CMD_DEL);
}

static int uid_cmd(int cmd, const char *uid)
{
	p.uid = atoi(uid);
	return send_cmd(cmd);
}

/* Baca seluruh pohon lewat read() dan mmap() seperti proses biasa. */
static void walk(const char *dir, int depth)
{
	DIR *d = opendir(dir);
	struct dirent *e;

	if (!d)
		return;
	while ((e = readdir(d))) {
		char path[4096], data[64];
		struct stat st;
		int fd;

		if (e->d_name[0] == '.')
			continue;
		snprintf(path, sizeof(path), "%s/%s", dir, e->d_name);
		if (!lstat(path, &st) && S_ISDIR(st.st_mode)) {
			if (depth < 4)
				walk(path, depth + 1);
			continue;
		}
		fd = open(path, O_RDONLY);
		if (fd < 0)
			continue;
		if (read(fd, data, sizeof(data)) > 0 && !fstat(fd, &st) && st.st_size) {
			char *m = mmap(NULL, 4096, PROT_READ, MAP_SHARED, fd, 0);

			if (m != MAP_FAILED) {
				(void)*(volatile char *)m;
				munmap(m, 4096);
			}
		}
		close(fd);
	}
	closedir(d);
}

/* Hanya readdir(): ls membuang nama yang gagal di lstat(). */
static int list(const char *dir)
{
	DIR *d = opendir(dir);
	struct dirent *e;

	if (!d)
		return -errno;
	while ((e = readdir(d)))
		if (e->d_name[0] != '.')
			puts(e->d_name);
	return closedir(d);
}

static void stress_step(int worker, long n, const char *target, const char *source)
{
	char a[512], b[512];
	int fd;

	switch (worker) {
	case 0: /* aturan berkas dan jalur virtual */
		snprintf(b, sizeof(b), "%s/a", source);
		snprintf(a, sizeof(a), "%s/dir/f1", target);
		add_rule(a, b, 0, 0);
		snprintf(a, sizeof(a), "%s/baru/x/y", target);
		add_rule(a, b, 0, 0);
		usleep(rand() % 400);
		del_rule(a);
		snprintf(a, sizeof(a), "%s/dir/f1", target);
		del_rule(a);
		break;
	case 1: /* aturan direktori, kadang seluruh aturan dibersihkan */
		snprintf(a, sizeof(a), "%s/vdir", target);
		snprintf(b, sizeof(b), "%s/rdir", source);
		add_rule(a, b, n & 1 ? OPAQUE : 0, 0);
		usleep(rand() % 600);
		if (n % 7)
			del_rule(a);
		else
			send_cmd(CMD_CLEAR_RULES);
		break;
	case 2: /* perubahan asli di direktori yang sama */
		snprintf(a, sizeof(a), "%s/dir/tmp", target);
		snprintf(b, sizeof(b), "%s/dir/f2", target);
		fd = open(a, O_CREAT | O_RDWR, 0644);
		if (fd >= 0) {
			if (write(fd, "z", 1) != 1)
				perror("write");
			close(fd);
		}
		rename(a, b);
		unlink(b);
		snprintf(a, sizeof(a), "%s/rdir/n", source);
		mkdir(a, 0755);
		rmdir(a);
		break;
	case 3: /* tekanan pada cache dentry dan inode */
		fd = open("/proc/sys/vm/drop_caches", O_WRONLY);
		if (fd >= 0) {
			if (write(fd, "2", 1) != 1)
				perror("drop_caches");
			close(fd);
		}
		usleep(3000);
		break;
	default:
		walk(target, 0);
	}
}

static int stress(const char *target, const char *source, int seconds)
{
	int bad = 0;

	for (int i = 0; i < 6; i++) {
		if (fork())
			continue;
		srand(i + 1);
		time_t end = time(NULL) + seconds;

		for (long n = 1; time(NULL) < end; n++)
			stress_step(i, n, target, source);
		_exit(0);
	}
	for (int st; wait(&st) > 0;)
		bad |= st;
	return bad;
}

static int mmap_write(const char *path, long len)
{
	int fd = open(path, O_RDWR);
	char *m;

	if (fd < 0 || ftruncate(fd, len))
		return -errno;
	m = mmap(NULL, len, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
	if (m == MAP_FAILED)
		return -errno;
	for (long i = 0; i < len; i++)
		m[i] = 'A' + i % 23;
	if (msync(m, len, MS_SYNC) || munmap(m, len) || fsync(fd))
		return -errno;
	return close(fd);
}

static int mmap_verify(const char *path, long len)
{
	int fd = open(path, O_RDONLY);
	char *b = calloc(1, len);
	long bad = 0;

	if (fd < 0 || !b || read(fd, b, len) != len)
		return 1;
	for (long i = 0; i < len; i++)
		bad += b[i] != (char)('A' + i % 23);
	if (bad)
		printf("  %ld dari %ld byte rusak\n", bad, len);
	return bad != 0;
}

/* Urutan init saat reboot: sync() oleh PID 1, lalu umount sumber. */
static int shutdown_check(const char *mnt, const char *injected, const char *target, const char *source)
{
	int ret;

	if (getpid() != 1)
		return 1;
	sync();
	printf("%s: sync PID 1 melepas aturan\n", access(injected, F_OK) ? "lulus" : "GAGAL");
	ret = add_rule(target, source, 0, 0);
	printf("%s: aturan baru ditolak saat shutdown (%d)\n", ret == -ESHUTDOWN ? "lulus" : "GAGAL", ret);
	usleep(300000);
	ret = umount(mnt) ? errno : 0;
	printf("%s: umount sumber saat shutdown (%d)\n", ret ? "GAGAL" : "lulus", ret);
	printf("=== SELESAI\n");
	fflush(stdout);
	reboot(RB_AUTOBOOT);
	return 1;
}

int main(int argc, char **argv)
{
	const char *op = argc > 1 ? argv[1] : "";
	int ret = -EINVAL;

	if (!strcmp(op, "version")) {
		ret = send_cmd(CMD_VERSION);
		printf("%.*s\n", (int)p.size, p.buf);
	} else if (!strcmp(op, "add") && argc >= 5) {
		ret = add_rule(argv[2], strcmp(argv[3], "-") ? argv[3] : NULL, atoi(argv[4]),
			       argc > 5 ? atoi(argv[5]) : 0);
	} else if (!strcmp(op, "del") && argc == 3) {
		ret = del_rule(argv[2]);
	} else if (!strcmp(op, "list") && argc == 3) {
		ret = list(argv[2]);
	} else if (!strcmp(op, "clear")) {
		ret = send_cmd(CMD_CLEAR_ALL);
	} else if (!strcmp(op, "adduid") && argc == 3) {
		ret = uid_cmd(CMD_ADD_UID, argv[2]);
	} else if (!strcmp(op, "deluid") && argc == 3) {
		ret = uid_cmd(CMD_DEL_UID, argv[2]);
	} else if (!strcmp(op, "whiteouts") && argc == 4) {
		ret = 0;
		for (int i = 0; i < atoi(argv[3]); i++) {
			char path[512];

			snprintf(path, sizeof(path), "%s/n%d", argv[2], i);
			ret |= add_rule(path, NULL, 4, 0);
		}
	} else if (!strcmp(op, "mmap-write") && argc == 4) {
		ret = mmap_write(argv[2], atol(argv[3]));
	} else if (!strcmp(op, "mmap-verify") && argc == 4) {
		ret = mmap_verify(argv[2], atol(argv[3]));
	} else if (!strcmp(op, "as") && argc >= 4) {
		if (setgid(atoi(argv[2])) || setuid(atoi(argv[2])))
			return 1;
		execvp(argv[3], argv + 3);
		return 1;
	} else if (!strcmp(op, "stress") && argc == 5) {
		ret = stress(argv[2], argv[3], atoi(argv[4]));
	} else if (!strcmp(op, "shutdown") && argc == 6) {
		ret = shutdown_check(argv[2], argv[3], argv[4], argv[5]);
	}
	if (ret)
		printf("  %s: %d\n", op, ret);
	return ret != 0;
}
