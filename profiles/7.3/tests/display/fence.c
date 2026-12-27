// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the extracted DRM v1 producer and FIFO with host synchronization. */
#include <assert.h>
#include <stdbool.h>
#include <pthread.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>

#define MAX_CRTC 3
#define MTK_DRM_CMDQ_ASYNC
#define MTK_DRM_ASYNC_HANDLE
#define U32_MAX UINT32_MAX
#define CRTC_PROP_PRES_FENCE_IDX 0
#define COUNT 4096

typedef int64_t ktime_t;
struct list_head { struct list_head *next, *prev; };
struct drm_crtc { unsigned int id; };
struct mtk_drm_crtc {
	struct drm_crtc base;
	atomic_int cmdq_done;
	atomic_uint signal_fence_task_wq;
};
struct state { struct drm_crtc *crtc; uint64_t prop_val[1]; };
struct device { int power_state; };
struct cmdq_cb_data { int err; void *data; };
struct mtk_cmdq_cb_data {
	struct drm_crtc *crtc;
	unsigned int pres_fence_idx;
	uint64_t signal_ts;
	struct cb_data_store *store_cb_data;
};

static struct list_head cb_data_list[MAX_CRTC];
static pthread_mutex_t cb_data_clock_lock = PTHREAD_MUTEX_INITIALIZER;
static int fail_alloc;

#define spin_lock_irqsave(lock, flags) do { (flags) = 0; pthread_mutex_lock(lock); } while (0)
#define spin_unlock_irqrestore(lock, flags) \
	do { (void)(flags); pthread_mutex_unlock(lock); } while (0)
#define list_first_entry_or_null(h, type, link) \
	((h)->next == (h) ? NULL : (type *)((char *)(h)->next - offsetof(type, link)))
#define kzalloc_obj(obj) (fail_alloc ? NULL : calloc(1, sizeof(obj)))
#define drm_crtc_index(c) ((c)->id)
#define to_mtk_crtc(c) ((struct mtk_drm_crtc *)(c))
#define atomic_set(ptr, val) atomic_store(ptr, val)
#define ktime_get() 123
#define wake_up_interruptible(wq) ((void)atomic_fetch_add(wq, 1))
#define trace_mtk_drm_fence(...) ((void)0)

static void list_add_tail(struct list_head *item, struct list_head *head)
{
	item->prev = head->prev;
	item->next = head;
	item->prev->next = item;
	head->prev = item;
}

static void list_del_init(struct list_head *item)
{
	item->prev->next = item->next;
	item->next->prev = item->prev;
	item->next = item->prev = item;
}

#include "fence.inc"

static struct mtk_drm_crtc displays[MAX_CRTC];
static struct state states[MAX_CRTC];
static struct mtk_cmdq_cb_data *frames[MAX_CRTC][COUNT];

static void *complete_frames(void *arg)
{
	struct mtk_drm_crtc *display = arg;
	unsigned int i;

	for (i = 0; i < COUNT; i++)
		ddp_cmdq_cb((struct cmdq_cb_data){ -(int)i, frames[display->base.id][i] });
	return NULL;
}

int main(void)
{
	pthread_t producers[MAX_CRTC][2];
	struct device power = { 1 };
	unsigned int i, j, k;

	assert(!mtk_alloc_frame_cb(MAX_CRTC));
	assert(!mtk_drm_pop_cb_data(MAX_CRTC));
	assert(!mtk_drm_add_cb_data((struct cmdq_cb_data){0}, MAX_CRTC, 0));
	fail_alloc = 1;
	assert(!mtk_alloc_frame_cb(0));
	fail_alloc = 0;
	for (i = 0; i < MAX_CRTC; i++) {
		cb_data_list[i].next = cb_data_list[i].prev = &cb_data_list[i];
		displays[i].base.id = i;
		states[i].crtc = &displays[i].base;
		for (j = 0; j < COUNT; j++) {
			struct mtk_cmdq_cb_data *cb = mtk_alloc_frame_cb(i);

			assert(cb);
			cb->crtc = states[i].crtc;
			cb->pres_fence_idx = 42;
			states[i].prop_val[0] = U32_MAX;
			assert(!stages(cb, &states[i], i, &power));
			assert(cb->pres_fence_idx == U32_MAX);
			states[i].prop_val[0] = j;
			assert(stages(cb, &states[i], i, NULL) == 1);
			assert(stages(cb, &states[i], i, &power) == (i == 2 ? 1 : 7));
			frames[i][j] = cb;
		}
	}
	/* Both producers visit the same frames in order. Retain the packets
	 * until all simulated callbacks have returned, just as CMDQ requires.
	 */
	for (i = 0; i < MAX_CRTC; i++)
		for (k = 0; k < 2; k++)
			assert(!pthread_create(&producers[i][k], NULL,
					       complete_frames, &displays[i]));

	for (j = 0; j < COUNT; j++)
		for (i = 0; i < MAX_CRTC; i++) {
			struct cb_data_store *entry;

			while (!(entry = mtk_drm_pop_cb_data(i)))
				sched_yield();
			assert(entry->data.data == frames[i][j]);
			assert(entry->data.err == -(int)j);
			assert(frames[i][j]->signal_ts == 123);
		}

	for (i = 0; i < MAX_CRTC; i++) {
		for (k = 0; k < 2; k++)
			assert(!pthread_join(producers[i][k], NULL));
		assert(!mtk_drm_pop_cb_data(i));
		assert(atomic_load(&displays[i].signal_fence_task_wq) == COUNT);
		for (j = 0; j < COUNT; j++)
			free(frames[i][j]);
	}
	puts("PASS DRM v1: 12288 frames, duplicate callbacks, FIFO, fence guards");
}
