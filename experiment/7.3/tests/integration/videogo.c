// SPDX-License-Identifier: GPL-2.0-only
/* Host model for a single VideoGo passive worker, with SP09 rate expectations. */
#include <assert.h>
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct list_head { struct list_head *next, *prev; };
struct delayed_work { int unused; };
#include "videogo_driver.h"
#include "videogo_public.h"

#define INIT_LIST_HEAD(h) do { (h)->next = (h); (h)->prev = (h); } while (0)
#define list_for_each_entry_safe(pos, tmp, head, member) \
	for (struct list_head *n = (head)->next, *next; \
	     n != (head) && (next = n->next, \
	     pos = (struct inst_node *)((char *)n - offsetof(struct inst_node, member)), \
	     (void)sizeof(tmp), true); n = next)
#define mutex_lock(m) do { assert(!*(m)); *(m) = true; } while (0)
#define mutex_unlock(m) do { assert(*(m)); *(m) = false; } while (0)
/* Linux abs() accepts enum operands as well as signed rates. */
#define abs(x) __builtin_abs((int)(x))
#define IS_ENABLED(CONFIG_option) 0
#define mtk_vgo_err(...) ((void)0)
#define mtk_vgo_info(...) ((void)0)
#define mtk_vgo_runnable_boost_enable false
#define atomic_cmpxchg(...) 0
#define atomic_inc(...) ((void)0)
#define send_service_info(...) assert(false)
#define videogo_send_delay_work(type, delay, data) ((void)(type), (void)(delay), (void)(data))
#define GFP_KERNEL 0
#define kmalloc(size, flags) ((void)(flags), malloc(size))
#define kfree(ptr) free(ptr)

static struct list_head inst_list[MAX_CODEC_TYPE];
static bool inst_list_mutex[MAX_CODEC_TYPE];
static int target_fps_count[MAX_CODEC_TYPE], alive_count[MAX_CODEC_TYPE], isTranscoding;

static void list_add(struct list_head *n, struct list_head *head)
{
	n->next = head->next;
	n->prev = head;
	head->next->prev = n;
	head->next = n;
}

static void list_del(struct list_head *n)
{
	n->next->prev = n->prev;
	n->prev->next = n->next;
}

#include "callbacks.inc"

static void instance(int event, int type, int id, int fps)
{
	struct inst_init_data info = {
		.inst_type = type, .ctx_id = id, .caller_pid = id,
		.oprate = fps, .width = 1920, .height = 1080,
	};

	assert(videogo_process_data(event, &info) == VGO_IDLE);
	assert(!inst_list_mutex[type]);
}

static void update(int type, int id, int fps)
{
	struct inst_data data = { .inst_type = type, .ctx_id = id, .oprate = fps };

	assert(videogo_process_data(VGO_RECV_RUNNING_UPDATE, &data) == VGO_IDLE);
	assert(!inst_list_mutex[type]);
}

static void single(int fps)
{
	instance(VGO_RECV_INSTANCE_INC, VDEC, 1, fps);
	assert(playback() == (fps >= 1 && fps <= 60));
	update(VDEC, 1, fps);
	assert(playback() == (fps >= 0 && fps <= 72));
	instance(VGO_RECV_INSTANCE_DEC, VDEC, 1, fps);
	assert(!target_fps_count[VDEC] && !alive_count[VDEC] && !playback());
}

int main(void)
{
	for (int i = 0; i < MAX_CODEC_TYPE; i++)
		INIT_LIST_HEAD(&inst_list[i]);
	single(INT_MIN);
	for (int fps = -1; fps <= 1441; fps++)
		single(fps);
	single(INT_MAX);

	/* Closing before the first measurement must undo only the ADD. */
	for (int fps = 0; fps <= 73; fps++) {
		instance(VGO_RECV_INSTANCE_INC, VDEC, 1, fps);
		instance(VGO_RECV_INSTANCE_DEC, VDEC, 1, fps);
		assert(!target_fps_count[VDEC] && !alive_count[VDEC]);
	}

	/* A second decoder still uses its initial framework rate. */
	instance(VGO_RECV_INSTANCE_INC, VDEC, 1, 60);
	instance(VGO_RECV_INSTANCE_INC, VDEC, 2, 90);
	update(VDEC, 1, 72);
	assert(target_fps_count[VDEC] == 1 && !playback());
	instance(VGO_RECV_INSTANCE_DEC, VDEC, 2, 90);
	assert(playback());
	instance(VGO_RECV_INSTANCE_INC, VDEC, 2, 30);
	assert(playback());
	update(VDEC, 2, 120);
	assert(!playback());
	update(VDEC, 2, 60);
	assert(playback());
	instance(VGO_RECV_INSTANCE_INC, VDEC, 3, 30);
	assert(!playback());
	instance(VGO_RECV_INSTANCE_DEC, VDEC, 3, 30);
	assert(playback());
	instance(VGO_RECV_INSTANCE_INC, VENC, 4, 30);
	assert(!playback());
	update(VENC, 4, 120);
	assert(!target_fps_count[VENC] && !playback());
	update(VENC, 4, 0);
	assert(target_fps_count[VENC] == 1 && !playback());
	instance(VGO_RECV_INSTANCE_DEC, VENC, 4, 30);
	assert(playback());
	instance(VGO_RECV_INSTANCE_DEC, VDEC, 1, 60);
	instance(VGO_RECV_INSTANCE_DEC, VDEC, 2, 30);
	assert(!playback());
	for (int i = 0; i < MAX_CODEC_TYPE; i++) {
		assert(!alive_count[i] && !target_fps_count[i]);
		assert(inst_list[i].next == &inst_list[i]);
	}
	puts("PASS VideoGo: 1445 rates, mixed decoders, encoder and early removal");
	return 0;
}
