// SPDX-License-Identifier: GPL-2.0-only
/* Host model for swap_cluster_populate(). Locks and allocation are simulated. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define SWP_SOLIDSTATE 1
#define PF_MEMALLOC 1
#define CLUSTER_FLAG_NONE 0
#define CLUSTER_FLAG_FREE 1
#define SWP_TABLE_USE_PAGE 1
#define SWAP_TABLE_HAS_ZEROFLAG 1
#define CONFIG_MEMCG 1
#define __GFP_HIGH 1
#define __GFP_NOMEMALLOC 2
#define __GFP_NOWARN 4
#define __GFP_ZERO 8
#define GFP_KERNEL 16

typedef unsigned int gfp_t;
struct swap_table { int entry; };
struct swap_memcg_table { int id; };
struct rcu_head { int pending; };
struct page { struct swap_table table; struct rcu_head rcu_head; };
struct folio { struct page page; };
struct swap_cluster_info {
	int flags, lock;
	struct swap_table *table;
	struct swap_memcg_table *memcg_table;
};
struct swap_info_struct { int flags, global_cluster_lock, free_clusters; };
static struct swap_info_struct si;
static struct swap_cluster_info ci;
static struct { int flags; } task, *current = &task;
static struct { int lock; } percpu_swap_cluster;
static int attempts, pages, warnings;
static bool stale, fail_memcg, no_memcg;
static struct rcu_head *pending;

#define this_cpu_ptr(p) (p)
#define lockdep_assert_held(p) assert(*(p) == 1)
#define spin_lock(p) do { assert(!*(p)); *(p) = 1; } while (0)
#define spin_unlock(p) do { lockdep_assert_held(p); *(p) = 0; } while (0)
#define local_lock spin_lock
#define local_unlock spin_unlock
#define VM_WARN_ON_ONCE(b) assert(!(b))
#define cluster_table_is_alloced(c) ((c)->table)
#define cluster_is_empty(c) (!(c)->flags)
#define folio_address(f) (&(f)->page.table)
#define page_address(p) (&(p)->table)
#define virt_to_folio(t) ((struct folio *)(t))
#define folio_page(f, i) (&(f)->page)
#define page_folio(p) ((struct folio *)(p))
#define folio_put(f) free(f)
#define kmem_cache_zalloc(cache, gfp) NULL
#define kmem_cache_free(cache, ptr) free(ptr)
#define mem_cgroup_disabled() no_memcg
#define kzalloc_obj(obj, gfp) (fail_memcg ? NULL : calloc(1, sizeof(obj)))
#define kfree free
#define container_of(p, type, member) ((type *)((char *)(p) - offsetof(type, member)))
#define rcu_access_pointer(p) (p)
#define call_rcu(head, fn) do { assert(!pending); pending = (head); } while (0)
#define rcu_assign_pointer(ptr, val) do { \
	lockdep_assert_held(&ci->lock); \
	assert(!(val) || (!ci->table && (no_memcg || ci->memcg_table))); \
	(ptr) = (val); \
} while (0)

static void move_cluster(struct swap_info_struct *s, struct swap_cluster_info *c,
			 int *list, int flag)
{
	assert(c->lock && !c->flags && list == &s->free_clusters);
	c->flags = flag;
	(*list)++;
}

#if EXPECT_RESERVE
#define __init
#define __ro_after_init
#define pr_warn(msg) (warnings++)

struct mempool {
	int available, capacity;
	size_t size;
};

static struct mempool primary, companion;
static int fail_init;

static struct mempool *create_pool(struct mempool *pool, int count, size_t size)
{
	if (fail_init == (pool == &primary ? 1 : 2))
		return NULL;
	*pool = (struct mempool){ count, count, size };
	return pool;
}

#define mempool_create_page_pool(n, order) create_pool(&primary, n, sizeof(struct folio))
#define mempool_create_kmalloc_pool(n, size) create_pool(&companion, n, size)

static void *mempool_alloc_preallocated(struct mempool *pool)
{
	assert(current->flags & PF_MEMALLOC);
	assert(ci.lock && percpu_swap_cluster.lock && attempts == 1);
	if (!pool->available)
		return NULL;
	pool->available--;
	/* Recycled metadata must not leak into the next cluster. */
	return memset(malloc(pool->size), 0xa5, pool->size);
}

static bool mempool_is_saturated(struct mempool *pool)
{
	return pool->available == pool->capacity;
}

static void mempool_free(void *element, struct mempool *pool)
{
	if (element) {
		assert(pool->available < pool->capacity);
		pool->available++;
		free(element);
	}
}
#endif

static struct folio *folio_alloc(gfp_t gfp, int order)
{
	assert(!order);
	assert(gfp == (__GFP_HIGH | __GFP_NOMEMALLOC | __GFP_ZERO |
		       (attempts ? GFP_KERNEL : __GFP_NOWARN)));
	assert(ci.lock == !attempts && percpu_swap_cluster.lock == !attempts);
	assert(si.global_cluster_lock == (!attempts && !si.flags));
	if (attempts++ && stale)
		ci.flags = CLUSTER_FLAG_FREE;
	if (!pages) {
		if (!(gfp & __GFP_NOWARN))
			warnings++;
		return NULL;
	}
	pages--;
	return calloc(1, sizeof(struct folio));
}

#include "swap-functions.h"

static void exercise(int solid, int reclaim, int available, bool race,
		     bool memcg_error, bool success, int tries)
{
	attempts = warnings = 0;
	current->flags = reclaim;
	stale = race;
	fail_memcg = memcg_error;
	pages = available;
	ci = (struct swap_cluster_info){ .lock = 1 };
	si = (struct swap_info_struct){ .flags = solid, .global_cluster_lock = !solid };
	percpu_swap_cluster.lock = 1;
	assert(swap_cluster_populate(&si, &ci) == (success ? &ci : NULL));
	assert(attempts == tries);
	assert(warnings == (tries == 2 && !available));
	assert(percpu_swap_cluster.lock && si.global_cluster_lock == !solid);
	assert(ci.lock == success && !!ci.table == success);
	assert(!!ci.memcg_table == (success && !no_memcg));
	assert(si.free_clusters == (!success && !race));
	if (success) {
		assert(!ci.table->entry && (!ci.memcg_table || !ci.memcg_table->id));
		swap_cluster_free_table(&ci);
		assert(!ci.table && !ci.memcg_table && pending);
	}
	if (pending) {
#if EXPECT_RESERVE
		int before = primary.available;
#endif
		swap_cluster_free_table_folio_rcu_cb(pending);
		pending = NULL;
#if EXPECT_RESERVE
		assert(primary.available == before + (before < primary.capacity));
#endif
	}
}

int main(void)
{
	for (int solid = 0; solid <= 1; solid++) {
#if EXPECT_RESERVE
		swap_table_reserve_init();
		assert(primary.available == 32 && companion.available == 32);
#endif
		exercise(solid, PF_MEMALLOC, 1, false, false, true, 1);
		exercise(solid, 0, 0, false, false, false, 2);
		exercise(solid, 0, 0, true, false, false, 2);
		exercise(solid, PF_MEMALLOC, 0, false, false, EXPECT_RESERVE, 2 - EXPECT_RESERVE);
		exercise(solid, PF_MEMALLOC, 0, false, true, EXPECT_RESERVE, 2 - EXPECT_RESERVE);
		no_memcg = true;
		exercise(solid, PF_MEMALLOC, 0, false, true, EXPECT_RESERVE, 2 - EXPECT_RESERVE);
		no_memcg = false;
#if EXPECT_RESERVE
		assert(primary.available == 32 && companion.available == 32);
		primary.available = 0;
		exercise(solid, PF_MEMALLOC, 0, false, false, false, 2);
		exercise(solid, PF_MEMALLOC, 0, true, false, false, 2);
		exercise(solid, PF_MEMALLOC, 1, false, true, true, 1);
		assert(primary.available == 1);
		/* One reserved page, no companion. Clean up before retry. */
		companion.available = 0;
		primary.available = 1;
		exercise(solid, PF_MEMALLOC, 0, false, true, false, 2);
		assert(primary.available == 1);
#endif
	}
#if EXPECT_RESERVE
	fail_init = 2;
	swap_table_reserve_init();
	assert(swap_table_pool && !swap_memcg_pool && warnings);
	exercise(1, PF_MEMALLOC, 0, false, true, false, 2);
	fail_init = 1;
	swap_table_reserve_init();
	assert(!swap_table_pool && warnings);
	exercise(1, PF_MEMALLOC, 0, false, false, false, 2);
#endif
	printf("swap: reserve=%d OK\n", EXPECT_RESERVE);
	return 0;
}
