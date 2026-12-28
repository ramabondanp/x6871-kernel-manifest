// SPDX-License-Identifier: GPL-2.0-only
/* Host model of file references for the real mtk_ccd buffer release path. */
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define KERNEL_VERSION(a, b, c) (((a) << 16) + ((b) << 8) + (c))
#define LINUX_VERSION_CODE KERNEL_VERSION(7, 3, 0)
#define DMA_BIDIRECTIONAL 0
#define MAX_NUMBER_OF_BUFFER 128
#define unlikely(x) (x)
#define mutex_lock(x) ((void)(x))
#define mutex_unlock(x) ((void)(x))
#define dev_info(dev, ...) ((void)(dev))
#define dev_dbg(dev, ...) ((void)(dev))
#define pr_info(...) ((void)0)

typedef uint64_t dma_addr_t;
struct device { int refs; };
struct file { long refs; bool installed; int fd; int bad_puts; int after_free; };
struct dma_buf { struct file *file; };
struct dma_buf_attachment { int unused; };
struct sg_table { int unused; };
struct iosys_map { void *vaddr; };
struct mem_obj { dma_addr_t iova; unsigned int len; void *va; };
struct mtk_ccd_mem { void *mem_priv; size_t size; };
struct mtk_ccd_memory {
	struct device *dev;
	int mmap_lock;
	unsigned int num_buffers;
	struct mtk_ccd_mem bufs[MAX_NUMBER_OF_BUFFER];
};
struct mtk_ccd { struct mtk_ccd_memory *ccd_memory; };
struct task { void *files; };

static struct file file;
static struct task task;
static struct task *current = &task;

static void ref_put(void)
{
	if (file.refs <= 0)
		file.bad_puts++;	/* __file_ref_put_badval() in the kernel */
	file.refs--;
}

static void touch(struct dma_buf *dbuf)
{
	if (dbuf->file->refs <= 0)
		dbuf->file->after_free++;
}

static long file_count(struct file *f) { return f->refs; }
static void dma_heap_buffer_free(struct dma_buf *dbuf) { (void)dbuf; ref_put(); }

/* fd_install() takes over the reference of the caller. */
static int dma_buf_fd(struct dma_buf *dbuf, int flags)
{
	(void)flags;
	dbuf->file->installed = true;
	return dbuf->file->fd;
}

static struct dma_buf *dma_buf_get(int fd)
{
	assert(file.installed && fd == file.fd);
	file.refs++;
	return NULL;
}

static int close_fd(unsigned int fd)
{
	if (!file.installed || fd != (unsigned int)file.fd)
		return -EBADF;
	file.installed = false;
	ref_put();
	return 0;
}

static int dma_buf_vmap_unlocked(struct dma_buf *dbuf, struct iosys_map *map)
{
	touch(dbuf);
	map->vaddr = &file;
	return 0;
}

static void dma_buf_vunmap_unlocked(struct dma_buf *dbuf, struct iosys_map *map)
{
	(void)map;
	touch(dbuf);
}

static void dma_buf_unmap_attachment_unlocked(struct dma_buf_attachment *a, struct sg_table *t, int d)
{
	(void)a; (void)t; (void)d;
}

static void dma_buf_detach(struct dma_buf *dbuf, struct dma_buf_attachment *a)
{
	(void)a;
	touch(dbuf);
}

static void put_device(struct device *dev) { dev->refs--; }
#define kfree free

#include "ccd_funcs.inc"

enum { FD_OPEN, FD_CLOSED, NO_FILES, NO_FD };

static int run(const char *name, int scenario, bool mapped)
{
	struct device dev = { .refs = 1 };
	struct mtk_ccd_memory memory = { .dev = &dev };
	struct mtk_ccd ccd = { .ccd_memory = &memory };
	struct dma_buf dbuf = { .file = &file };
	struct dma_buf_attachment attach;
	struct sg_table sgt;
	struct mtk_ccd_buf *buf = calloc(1, sizeof(*buf));
	struct mem_obj obj = { .len = 4096, .va = &attach };
	bool ok;
	int fd;

	assert(buf);
	file = (struct file){ .refs = 1, .fd = 42 };
	task.files = &task;
	*buf = (struct mtk_ccd_buf){ .dev = &dev, .vaddr = obj.va, .size = obj.len,
		.dma_sgt = &sgt, .dbuf = &dbuf, .db_attach = &attach };
	memory.bufs[0] = (struct mtk_ccd_mem){ .mem_priv = buf, .size = obj.len };
	memory.num_buffers = 1;

	if (scenario != NO_FD) {
		fd = mtk_ccd_get_buffer_fd(&ccd, buf);
		assert(fd == 42 && file.refs == 2);
		if (mapped)
			file.refs++;	/* mmap() keeps its own reference */
		if (scenario == FD_CLOSED)
			close_fd(fd);
		if (scenario == NO_FILES)
			task.files = NULL;
		assert(!mtk_ccd_put_buffer_fd(&ccd, &obj, fd));
	}
	assert(!mtk_ccd_put_buffer(&ccd, &obj));
	assert(memory.num_buffers == 0 && dev.refs == 0);
	if (scenario == NO_FILES)
		close_fd(fd);	/* the process that owns the fd table exits */
	if (mapped)
		ref_put();	/* munmap() */

	ok = !file.refs && !file.bad_puts && !file.after_free;
	printf("%s %-28s refs=%ld bad_puts=%d after_free=%d\n", ok ? "OK   " : "GAGAL",
	       name, file.refs, file.bad_puts, file.after_free);
	return !ok;
}

int main(void)
{
	int bad = 0;

	bad += run("fd terbuka", FD_OPEN, false);
	bad += run("fd ditutup userspace", FD_CLOSED, false);
	bad += run("tanpa current->files", NO_FILES, false);
	bad += run("fd terbuka dan mmap", FD_OPEN, true);
	bad += run("fd ditutup dan mmap", FD_CLOSED, true);
	bad += run("tanpa current->files, mmap", NO_FILES, true);
	bad += run("tanpa fd", NO_FD, false);
	return bad != 0;
}
