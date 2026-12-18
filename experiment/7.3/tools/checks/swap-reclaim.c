// SPDX-License-Identifier: GPL-2.0-only
/* Host model for swap_cluster_populate(). Locks and allocation are simulated. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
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
struct folio { struct swap_table table; };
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
static int attempts, drains, pinned, pages, cached, freed;
static bool stale, fail_memcg;

#define this_cpu_ptr(p) (p)
#define lockdep_assert_held(p) assert(*(p) == 1)
#define spin_lock(p) do { assert(!*(p)); *(p) = 1; } while (0)
#define spin_unlock(p) do { lockdep_assert_held(p); *(p) = 0; } while (0)
#define local_lock spin_lock
#define local_unlock spin_unlock
#define migrate_disable() spin_lock(&pinned)
#define migrate_enable() spin_unlock(&pinned)
#define VM_WARN_ON_ONCE(b) assert(!(b))
#define cluster_table_is_alloced(c) ((c)->table)
#define cluster_is_empty(c) (!(c)->flags)
#define folio_address(f) (&(f)->table)
#define kmem_cache_zalloc(cache, gfp) NULL
#define mem_cgroup_disabled() false
#define kzalloc_obj(obj, gfp) (fail_memcg ? NULL : calloc(1, sizeof(obj)))
#define kfree free
#define swap_cluster_free_count_table(t) do { free(t); freed++; } while (0)
#define rcu_assign_pointer(ptr, val) do { \
	lockdep_assert_held(&ci->lock); \
	assert(ci->memcg_table && !ci->table); \
	(ptr) = (val); \
} while (0)

static void move_cluster(struct swap_info_struct *s, struct swap_cluster_info *c,
			 int *list, int flag)
{
	assert(c->lock && !c->flags && list == &s->free_clusters);
	c->flags = flag;
	(*list)++;
}

#if EXPECT_DRAIN
static void drain_local_pages(void *zone)
{
	assert(!zone && pinned && !ci.lock && !si.global_cluster_lock);
	assert(!percpu_swap_cluster.lock && attempts == 1);
	pages += cached;
	cached = 0;
	drains++;
}
#endif

static struct folio *folio_alloc(gfp_t gfp, int order)
{
	assert(!order && !pinned);
	assert(gfp == (__GFP_HIGH | __GFP_NOMEMALLOC | __GFP_ZERO |
		       (attempts ? GFP_KERNEL : __GFP_NOWARN)));
	assert(ci.lock == !attempts && percpu_swap_cluster.lock == !attempts);
	assert(si.global_cluster_lock == (!attempts && !si.flags));
	if (attempts++ && stale)
		ci.flags = CLUSTER_FLAG_FREE;
	if (!pages)
		return NULL;
	pages--;
	return calloc(1, sizeof(struct folio));
}

#include "swap-functions.h"

static void exercise(int solid, int reclaim, int available, int local,
		     bool race, bool memcg_error)
{
	bool retry = !available || memcg_error;
	bool drain = EXPECT_DRAIN && retry && reclaim;
	bool success = (available || (drain && local)) && !race && !memcg_error;

	attempts = drains = freed = 0;
	current->flags = reclaim;
	stale = race;
	fail_memcg = memcg_error;
	pages = available;
	cached = local;
	ci = (struct swap_cluster_info){ .lock = 1 };
	si = (struct swap_info_struct){ .flags = solid, .global_cluster_lock = !solid };
	percpu_swap_cluster.lock = 1;
	assert(swap_cluster_populate(&si, &ci) == (success ? &ci : NULL));
	assert(drains == drain && attempts == 1 + retry && !pinned);
	assert(percpu_swap_cluster.lock && si.global_cluster_lock == !solid);
	assert(ci.lock == success && !!ci.table == success && !!ci.memcg_table == success);
	assert(si.free_clusters == (!success && !race));
	assert(freed == available + local - pages - cached - success);
	free(ci.table);
	free(ci.memcg_table);
}

int main(void)
{
	for (int solid = 0; solid <= 1; solid++) {
		exercise(solid, PF_MEMALLOC, 1, 1, false, false);
		exercise(solid, PF_MEMALLOC, 0, 1, false, false);
		exercise(solid, PF_MEMALLOC, 0, 0, false, false);
		exercise(solid, 0, 0, 1, false, false);
		exercise(solid, PF_MEMALLOC, 0, 1, true, false);
		exercise(solid, PF_MEMALLOC, 2, 0, false, true);
	}
	printf("swap: 12 kasus lulus, drain=%d\n", EXPECT_DRAIN);
	return 0;
}
