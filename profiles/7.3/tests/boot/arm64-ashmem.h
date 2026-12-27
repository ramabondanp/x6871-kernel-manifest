/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X6871_ARM64_ASHMEM_H
#define X6871_ARM64_ASHMEM_H

/* From drivers/staging/android/uapi/ashmem.h, which is not an exported header. */
#define ASHMEM_SET_SIZE		_IOW(0x77, 3, size_t)
#define ASHMEM_SET_PROT_MASK	_IOW(0x77, 5, unsigned long)

/* Android shares fonts and system state this way: fill, revoke PROT_WRITE, map read-only. */
static void ashmem_regions(void)
{
	const int bytes = 4 * PAGE, rw = PROT_READ | PROT_WRITE;
	int fd = open("/dev/ashmem", O_RDWR);
	unsigned char *p, *private;

	CHECK(fd >= 0 && ioctl(fd, ASHMEM_SET_SIZE, bytes) == 0);
	p = mmap(NULL, bytes, rw, MAP_SHARED, fd, 0);
	CHECK(p != MAP_FAILED);
	memset(p, 0x5a, bytes);
	CHECK(munmap(p, bytes) == 0);

	/* Private mappings are anonymous memory, not a copy of the region. */
	private = mmap(NULL, bytes, rw, MAP_PRIVATE, fd, 0);
	CHECK(private != MAP_FAILED);
	CHECK(private[0] == 0 && private[bytes - 1] == 0);
	private[PAGE] = 1;
	CHECK(private[PAGE] == 1 && munmap(private, bytes) == 0);

	CHECK(ioctl(fd, ASHMEM_SET_PROT_MASK, PROT_READ) == 0);
	p = mmap(NULL, bytes, PROT_READ, MAP_SHARED, fd, 0);
	CHECK(p != MAP_FAILED);
	CHECK(p[0] == 0x5a && p[bytes - 1] == 0x5a);
	/* The mask must stay enforced after mmap(). */
	CHECK(syscall(__NR_mprotect, p, bytes, rw) == -1 && errno == EACCES);
	CHECK(mmap(NULL, bytes, rw, MAP_SHARED, fd, 0) == MAP_FAILED && errno == EPERM);
	CHECK(munmap(p, bytes) == 0);
	close(fd);
	report("X6871 ASHMEM readonly=1 private=1\n");
}

#endif
