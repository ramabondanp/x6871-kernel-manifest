// SPDX-License-Identifier: GPL-2.0-only
/* Model host untuk fungsi Mali a16w. Register, DMA dan RCU disimulasikan. */
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t u64;
typedef u64 base_mem_alloc_flags;
typedef int atomic_t, kbase_refcount_t;

#define __user
#define PAGE_SIZE 4096UL
#define PAGE_SHIFT 12
#define PAGE_ALIGN(x) (((x) + PAGE_SIZE - 1) & ~(PAGE_SIZE - 1))
#define U64_MAX UINT64_MAX
#define KERNEL_VERSION(a, b, c) (((a) << 16) + ((b) << 8) + (c))
#define LINUX_VERSION_CODE KERNEL_VERSION(7, 4, 0)
#define IS_ENABLED(x) 0
#define likely(x) (x)
#define unlikely(x) (x)
#define container_of(p, t, m) ((t *)((char *)(p) - offsetof(t, m)))
#define IS_ERR_OR_NULL(p) (!(p))
#define WARN_ON(x) ({ bool w_ = (x); if (w_) fail("WARN_ON " #x); w_; })
#define WARN_ONCE(x, ...) ({ bool w_ = (x); if (w_) fail("WARN_ONCE " #x); w_; })
#define dev_warn(...) do { } while (0)
#define dev_err(...) do { } while (0)
#define pool_dbg(...) do { } while (0)
#define KBASE_KTRACE_ADD(...) do { } while (0)
#define KBASE_KTRACE_ADD_CSF_GRP_Q(...) do { } while (0)
#define lockdep_assert_held(x) do { } while (0)
#define atomic_dec(p) (--*(p))
#define atomic_read(p) (*(p))
#define atomic_set(p, v) (*(p) = (v))
#define atomic_inc_return(p) (++*(p))
#define kbase_refcount_dec_and_test(p) (--*(p) == 0)
#define kfree free
#define u64_to_user_ptr(x) ((void *)(uintptr_t)(x))
#define GFP_KERNEL 0

static void fail(const char *why)
{
	fprintf(stderr, "GAGAL %s\n", why);
	exit(1);
}

#define CHECK(x) do { if (!(x)) fail(#x); } while (0)

struct mutex { bool held; };

static int copy_to_fails;
#define copy_from_user(d, s, n) (memcpy(d, s, n), 0)
#define copy_to_user(d, s, n) (copy_to_fails ? (n) : (memcpy(d, s, n), 0UL))

/* Scheduler */
enum { SCHED_INACTIVE, SCHED_BUSY };

struct completion { int done; };

struct kbase_csf_scheduler {
	struct mutex lock;
	atomic_t pending_tock_work;
	int state;
	unsigned long last_schedule;
	u32 total_runnable_grps;
	struct completion kthread_signal;
};

struct kbase_mgm_ops {
	bool (*mgm_get_import_memory_cached_access_permitted)(void *mgm, void *data);
};

struct kbase_mgm { struct kbase_mgm_ops ops; };

struct kbase_device {
	void *dev;
	struct {
		struct kbase_csf_scheduler scheduler;
		struct { struct { u32 stream_num; } *groups; } global_iface;
	} csf;
	struct kbase_mgm *mgm_dev;
	atomic_t live_fence_metadata;
};

struct kbase_context {
	struct kbase_device *kbdev;
	struct { struct mutex lock; } csf;
};

static void mutex_lock(struct mutex *m)
{
	CHECK(!m->held);
	m->held = true;
}

static void mutex_unlock(struct mutex *m)
{
	CHECK(m->held);
	m->held = false;
}

/* clear_faults */
struct kbase_queue {
	bool clear_faults;
	u32 csi_index;
	u64 saved_cmd_ptr, sync_ptr;
	u32 status_wait, sync_value, sb_status, blocked_reason;
	void *group;
};

struct kbase_mem_phy_alloc;

struct kbase_va_region {
	void *user_data;
	u64 flags;
	size_t extension;
	struct kbase_mem_phy_alloc *cpu_alloc, *gpu_alloc;
};

struct kbase_ioctl_queue_group_clear_faults { u64 addr; u32 nr_queues; };

static struct kbase_va_region *regions[2];
#define kbase_gpu_vm_lock(k) do { } while (0)
#define kbase_gpu_vm_unlock(k) do { } while (0)
#define kbase_region_tracker_find_region_enclosing_address(k, a) ((a) < 2 ? regions[a] : NULL)
#define kbase_is_region_invalid_or_free(r) (!(r))

/* Fence */
struct rcu_head { struct rcu_head *next; void (*func)(struct rcu_head *rcu); };
struct module { int refs; };
struct dma_fence { int refs; struct rcu_head rcu; };

struct kbase_kcpu_dma_fence_meta {
	kbase_refcount_t refcount;
	struct kbase_device *kbdev;
	char timeline_name[16];
};

struct kbase_kcpu_dma_fence {
	struct dma_fence base;
	struct kbase_kcpu_dma_fence_meta *metadata;
	struct module *module;
};

static struct rcu_head *rcu_list;

static void call_rcu(struct rcu_head *head, void (*func)(struct rcu_head *rcu))
{
	head->func = func;
	head->next = rcu_list;
	rcu_list = head;
}

static void grace_period(void)
{
	while (rcu_list) {
		struct rcu_head *head = rcu_list;

		rcu_list = head->next;
		head->func(head);
	}
}

static void module_put(struct module *m)
{
	CHECK(m->refs-- > 0);
}

/* dma-buf */
struct dma_buf { size_t size; int refs; };
struct dma_buf_attachment { struct dma_buf *buf; bool mapped; };
enum kbase_memory_zone { SAME_VA_ZONE, CUSTOM_VA_ZONE };
enum { KBASE_MEM_TYPE_IMPORTED_UMM = 1 };
enum { MEMORY_GROUP_MANAGER_IMPORT_TYPE_DMA_BUF, DMA_BIDIRECTIONAL };
#define BASE_MEM_SAME_VA (1u << 0)
#define BASE_MEM_CACHED_CPU (1u << 1)
#define BASE_MEM_IMPORT_SHARED (1u << 2)
#define BASE_MEM_IMPORT_SYNC_ON_MAP_UNMAP (1u << 3)
#define BASE_MEM_NEED_MMAP (1u << 4)
#define BASE_MEM_PROTECTED (1u << 5)
#define KBASE_MEM_IMPORT_HAVE_PAGES (1u << 6)
#define KBASE_REG_FREE (1u << 0)
#define KBASE_REG_GPU_NX (1u << 1)
#define KBASE_REG_GROWABLE (1u << 2)
#define KBASE_REG_PROTECTED (1u << 3)
#define KBASE_REG_IMPORT_PAD (1u << 4)

struct memory_group_manager_import_data { int type; union { struct dma_buf *dma_buf; } u; };

struct kbase_mem_phy_alloc {
	int refs, type;
	size_t nents;
	union {
		struct {
			struct kbase_context *kctx;
			struct dma_buf *dma_buf;
			struct dma_buf_attachment *dma_attachment;
			unsigned int current_mapping_usage_count;
			void *sgt;
			bool need_sync;
		} umm;
	} imported;
};

static struct dma_buf test_buf;
static int fail_map, fail_flags, fail_alloc, unmaps, usage;

static struct dma_buf *dma_buf_get(int fd)
{
	test_buf.refs++;
	return &test_buf;
}

static void dma_buf_put(struct dma_buf *buf)
{
	CHECK(buf && buf->refs-- > 0);
}

static struct dma_buf_attachment *dma_buf_attach(struct dma_buf *buf, void *dev)
{
	struct dma_buf_attachment *at = calloc(1, sizeof(*at));

	at->buf = buf;
	return at;
}

static void dma_buf_detach(struct dma_buf *buf, struct dma_buf_attachment *at)
{
	CHECK(at && at->buf == buf);
	free(at);
}

static void dma_buf_unmap_attachment_unlocked(struct dma_buf_attachment *at, void *sgt, int dir)
{
	CHECK(at && sgt && at->mapped);
	at->mapped = false;
	unmaps++;
}

static void kbase_remove_dma_buf_usage(struct kbase_context *kctx,
				       struct kbase_mem_phy_alloc *alloc)
{
	usage--;
}

static bool kbase_csf_scheduler_delegate_imported_buf_alloc_free(struct kbase_mem_phy_alloc *alloc)
{
	/* Seperti aslinya, kbdev diambil dari kctx pada alokasi. */
	return !alloc->imported.umm.kctx->kbdev;
}

static void kref_free_umm(struct kbase_mem_phy_alloc *alloc);

static struct kbase_mem_phy_alloc *kbase_mem_phy_alloc_get(struct kbase_mem_phy_alloc *alloc)
{
	alloc->refs++;
	return alloc;
}

static void kbase_mem_phy_alloc_put(struct kbase_mem_phy_alloc *alloc)
{
	if (--alloc->refs == 0)
		kref_free_umm(alloc);
}

static struct kbase_mem_phy_alloc *kbase_alloc_create(struct kbase_context *kctx, size_t pages,
						      int type, int group)
{
	struct kbase_mem_phy_alloc *alloc = fail_alloc ? NULL : calloc(1, sizeof(*alloc));

	if (alloc) {
		alloc->refs = 1;
		alloc->type = type;
	}
	return alloc;
}

static int kbase_mem_umm_map_attachment(struct kbase_context *kctx, struct kbase_va_region *reg)
{
	if (fail_map)
		return -EINVAL;
	reg->gpu_alloc->imported.umm.sgt = &test_buf;
	reg->gpu_alloc->imported.umm.dma_attachment->mapped = true;
	usage++;
	return 0;
}

#define kbase_ctx_alloc_free_region(k, z, a, b) \
	((struct kbase_va_region *)calloc(1, sizeof(struct kbase_va_region)))
#define kbase_update_region_flags(k, r, f) (fail_flags ? -EINVAL : 0)
#define kbase_import_size_is_valid(k, n) true
#define kbase_ctx_compat_mode(k) false
#define get_umm_memory_group_id(k, b) 0

/* Status antrean */
struct kbase_csf_fw_io { struct kbase_device *kbdev; };
enum { CS_STATUS_WAIT, CS_STATUS_CMD_PTR_LO, CS_STATUS_CMD_PTR_HI, CS_STATUS_WAIT_SYNC_POINTER_LO,
       CS_STATUS_WAIT_SYNC_POINTER_HI, CS_STATUS_WAIT_SYNC_VALUE, CS_STATUS_SCOREBOARDS,
       CS_STATUS_BLOCKED_REASON, NR_STATUS };
#define CS_STATUS_WAIT_SYNC_WAIT_GET(x) (((x) >> 31) & 1)
#define CS_STATUS_WAIT_SB_MASK_GET(x) ((x) & 0xffff)
#define CS_STATUS_SCOREBOARDS_NONZERO_GET(x) ((x) & 0xffff)
#define CS_STATUS_BLOCKED_REASON_REASON_GET(x) ((x) & 0xf)
#define CS_STATUS_BLOCKED_ON_SB_WAIT 1
static u32 cs_status[NR_STATUS];
static int sync_met, evaluations;
#define kbase_csf_fw_io_stream_read(io, g, s, r) cs_status[r]

static bool evaluate_sync_update(struct kbase_queue *queue)
{
	evaluations++;
	return sync_met;
}

/* Pool */
struct page { bool synced; };
struct kbase_mem_pool { int pool_lock; };
static int pool_defer, pool_full, pool_syncs;
static enum { NOWHERE, DEFERRED, POOLED, FREED } page_place;

static void kbase_mem_pool_sync_page(struct kbase_mem_pool *pool, struct page *p)
{
	CHECK(page_place == NOWHERE);
	p->synced = true;
	pool_syncs++;
}

static bool pool_deferred(void)
{
	if (pool_defer)
		page_place = DEFERRED;
	return pool_defer;
}

#define kbase_mem_pool_add_deferred_if_required(pool, p) pool_deferred()
#define kbase_mem_pool_add_deferred_if_required_locked_no_free(pool, p) pool_deferred()
#define kbase_mem_pool_is_full(pool) pool_full
#define kbase_mem_pool_add(pool, p) (page_place = POOLED)
#define kbase_mem_pool_add_locked(pool, p) (page_place = POOLED)
#define kbase_mem_pool_free_page(pool, p) (page_place = FREED)
#define enqueue_free_pool_pages_work(pool) do { } while (0)

/* Sinyal fence */
struct base_fence { struct { int fd; } basep; };
struct base_kcpu_command_fence_info { u64 fence; };
struct sync_file { int *file; };
struct kbase_kcpu_command_queue { int lock; atomic_t fence_signal_pending_cnt; };
struct kbase_kcpu_command { struct { struct { struct dma_fence *fence; } fence; } info; };
static int fds, files, signal_fences;
static struct sync_file test_sync;

static int kbasep_kcpu_fence_signal_init(struct kbase_kcpu_command_queue *queue,
					 struct kbase_kcpu_command *cmd, struct base_fence *fence,
					 struct sync_file **sync, int *fd)
{
	static struct dma_fence out;

	fds++;
	files++;
	signal_fences++;
	*fd = fence->basep.fd = 7;
	*sync = &test_sync;
	cmd->info.fence.fence = &out;
	return 0;
}

#define fput(f) (files--)
#define put_unused_fd(fd) (CHECK_FD(fd), fds--)
#define CHECK_FD(fd) ((fd) == 7 ? 0 : (fail("fd salah"), 0))
#define fd_install(fd, f) do { } while (0)
#define kbase_fence_put(f) (signal_fences--)
#define fence_signal_timeout_start(q) do { } while (0)

/* Tock */
static int tock_left, actions, hold_actions, max_hold, resets;

static void schedule_actions(struct kbase_device *kbdev, bool is_tick)
{
	CHECK(kbdev->csf.scheduler.lock.held);
	actions++;
	if (++hold_actions > max_hold)
		max_hold = hold_actions;
	if (--tock_left > 0)
		kbdev->csf.scheduler.pending_tock_work = true;
}

static int atomic_cmpxchg(atomic_t *v, int old, int new)
{
	int cur = *v;

	if (cur == old)
		*v = new;
	return cur;
}

static void complete(struct completion *c)
{
	c->done++;
}

static int kbase_reset_gpu_try_prevent(struct kbase_device *kbdev)
{
	resets++;
	return 0;
}

#define kbase_reset_gpu_allow(k) (resets--)
#define kbase_debug_csf_fault_wait_completion(k) do { } while (0)
#define can_skip_scheduling(k) false
#define enqueue_gpu_idle_work(s) do { } while (0)
#define jiffies 1

#include "mali_funcs.inc"

static struct kbase_device kbdev;
static struct kbase_context kctx = { .kbdev = &kbdev };

static void test_clear_faults(void)
{
	__typeof__(*kbdev.csf.global_iface.groups) group = { .stream_num = 8 };
	struct kbase_queue queue = { 0 };
	struct kbase_va_region with = { .user_data = &queue }, without = { 0 };
	u64 addr[] = { 0, 1, 5 };
	struct kbase_ioctl_queue_group_clear_faults args = { (uintptr_t)addr, 2 };

	kbdev.csf.global_iface.groups = &group;
	regions[0] = &without;
	regions[1] = &with;
	CHECK(!kbase_csf_queue_group_clear_faults(&kctx, &args));
	CHECK(queue.clear_faults);
	args.nr_queues = 3;
	CHECK(kbase_csf_queue_group_clear_faults(&kctx, &args) == -EFAULT);
	args.nr_queues = 9;
	CHECK(kbase_csf_queue_group_clear_faults(&kctx, &args) == -EINVAL);
	CHECK(!kctx.csf.lock.held);
}

static struct module mod;

static struct kbase_kcpu_dma_fence *new_fence(struct kbase_kcpu_dma_fence_meta *meta)
{
	struct kbase_kcpu_dma_fence *fence = calloc(1, sizeof(*fence));

	meta->refcount++;
	fence->metadata = meta;
	fence->module = &mod;
	mod.refs++;
	return fence;
}

static struct kbase_kcpu_dma_fence_meta *new_meta(void)
{
	struct kbase_kcpu_dma_fence_meta *meta = calloc(1, sizeof(*meta));

	meta->refcount = 1;
	meta->kbdev = &kbdev;
	strcpy(meta->timeline_name, "0-1_2-3-kcpu");
	kbdev.live_fence_metadata++;
	return meta;
}

static void test_fence_rcu(void)
{
	struct kbase_kcpu_dma_fence_meta *meta = new_meta();
	struct kbase_kcpu_dma_fence *fence = new_fence(meta);
	const char *name;

	/* Antrean sudah dihapus, pembaca RCU masih memegang pointer fence. */
	kbase_kcpu_dma_fence_meta_put(meta);
	kbase_fence_release(&fence->base);
	name = kbase_fence_get_timeline_name(&fence->base);
	CHECK(!strcmp(name, "0-1_2-3-kcpu"));
	grace_period();
	CHECK(!mod.refs && !kbdev.live_fence_metadata);
}

static void test_fence_meta(void)
{
	struct kbase_kcpu_dma_fence_meta *meta = new_meta();
	struct kbase_kcpu_dma_fence *a = new_fence(meta), *b = new_fence(meta);

	kbase_fence_release(&a->base);
	grace_period();
	kbase_kcpu_dma_fence_meta_put(meta);
	CHECK(kbdev.live_fence_metadata == 1);
	CHECK(!strcmp(kbase_fence_get_timeline_name(&b->base), "0-1_2-3-kcpu"));
	b->module = NULL;
	mod.refs--;
	kbase_fence_release(&b->base);
	grace_period();
	CHECK(!mod.refs && !kbdev.live_fence_metadata);
}

static struct kbase_va_region *import(void)
{
	static struct kbase_mgm mgm;
	base_mem_alloc_flags flags = 0;
	u64 pages;

	kbdev.mgm_dev = &mgm;
	test_buf = (struct dma_buf){ .size = 8192, .refs = 1 };
	return kbase_mem_from_umm(&kctx, 3, &pages, &flags, 0);
}

static void import_failed(void)
{
	CHECK(!import());
	CHECK(test_buf.refs == 1 && !unmaps && !usage);
}

static void test_umm_ok(void)
{
	struct kbase_va_region *reg = import();

	CHECK(reg && test_buf.refs == 2 && usage == 1);
	CHECK(reg->gpu_alloc->imported.umm.current_mapping_usage_count == 1);
	CHECK((reg->flags & KBASE_REG_GPU_NX) && reg->cpu_alloc == reg->gpu_alloc);
	kbase_mem_phy_alloc_put(reg->cpu_alloc);
	kbase_mem_phy_alloc_put(reg->gpu_alloc);
	free(reg);
	CHECK(test_buf.refs == 1 && unmaps == 1 && !usage);
}

static void test_wait_state(void)
{
	struct kbase_csf_fw_io io = { &kbdev };

	for (u32 sync = 0; sync < 2; sync++)
		for (u32 reason = 0; reason < 7; reason++)
			for (u32 mask = 0; mask < 65536; mask += 257)
				for (sync_met = 0; sync_met < 2; sync_met++) {
					struct kbase_queue q = { .status_wait = 0xdead };
					bool sb = reason == CS_STATUS_BLOCKED_ON_SB_WAIT;
					bool want = sb || (sync && !sync_met);

					evaluations = 0;
					cs_status[CS_STATUS_WAIT] = sync << 31 | mask;
					cs_status[CS_STATUS_BLOCKED_REASON] = reason;
					CHECK(save_cs_wait_state(&io, 0, &q) == want);
					CHECK(evaluations == (sync && !sb));
					CHECK(q.status_wait == (want ? cs_status[CS_STATUS_WAIT] : 0));
				}
}

static void test_pool_sync(void)
{
	struct kbase_mem_pool pool = { 0 };

	for (int i = 0; i < 16; i++) {
		struct page p = { 0 };
		bool dirty = i & 1;

		pool_defer = !!(i & 2);
		pool_full = !!(i & 4);
		pool_syncs = 0;
		page_place = NOWHERE;
		if (i & 8)
			kbase_mem_pool_free_locked(&pool, &p, dirty);
		else
			kbase_mem_pool_free(&pool, &p, dirty);
		CHECK(page_place == (pool_defer ? DEFERRED : pool_full ? FREED : POOLED));
		CHECK(p.synced == dirty && pool_syncs == dirty);
	}
}

static void test_fence_fd(void)
{
	struct kbase_kcpu_command_queue queue = { 0 };
	struct kbase_kcpu_command cmd = { 0 };
	struct base_fence user = { { -1 } };
	struct base_kcpu_command_fence_info info = { (uintptr_t)&user };

	CHECK(!kbase_kcpu_fence_signal_prepare(&queue, &info, &cmd));
	CHECK(user.basep.fd == 7 && fds == 1 && files == 1 && signal_fences == 1);
	copy_to_fails = 1;
	CHECK(kbase_kcpu_fence_signal_prepare(&queue, &info, &cmd) == -EFAULT);
	CHECK(files == 1 && signal_fences == 1 && !cmd.info.fence.fence);
	CHECK(fds == 1);
}

static void test_tock(void)
{
	struct kbase_csf_scheduler *s = &kbdev.csf.scheduler;

	for (int work = 0; work <= 257; work++) {
		tock_left = work;
		actions = 0;
		s->pending_tock_work = work > 0;
		s->kthread_signal.done = 1;
		/* Thread hanya bangun bila ada sinyal, seperti kthread aslinya. */
		while (s->kthread_signal.done) {
			s->kthread_signal.done = 0;
			hold_actions = 0;
			if (s->pending_tock_work)
				schedule_on_tock(&kbdev);
			CHECK(!s->lock.held && !resets && s->state == SCHED_INACTIVE);
		}
		CHECK(actions == work && !s->pending_tock_work);
	}
	CHECK(max_hold <= 4);
}

int main(int argc, char **argv)
{
	const char *name = argc > 1 ? argv[1] : "";

	if (!strcmp(name, "clear-faults"))
		test_clear_faults();
	else if (!strcmp(name, "fence-rcu"))
		test_fence_rcu();
	else if (!strcmp(name, "fence-meta"))
		test_fence_meta();
	else if (!strcmp(name, "umm-ok"))
		test_umm_ok();
	else if (!strcmp(name, "umm-map"))
		fail_map = 1, import_failed();
	else if (!strcmp(name, "umm-flags"))
		fail_flags = 1, import_failed();
	else if (!strcmp(name, "umm-alloc"))
		fail_alloc = 1, import_failed();
	else if (!strcmp(name, "wait-state"))
		test_wait_state();
	else if (!strcmp(name, "pool-sync"))
		test_pool_sync();
	else if (!strcmp(name, "fence-fd"))
		test_fence_fd();
	else if (!strcmp(name, "tock"))
		test_tock();
	else
		fail("kasus tidak dikenal");
	return 0;
}
