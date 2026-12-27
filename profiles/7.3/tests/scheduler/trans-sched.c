// SPDX-License-Identifier: GPL-2.0-only
/* Native entry points for the SP09/SP20 differential tests. */
#include <stddef.h>
#include "trans_sched_abi.h"
#include "trans_ux_policy.h"

_Static_assert(offsetof(struct trans_ux_tag, tags) == 4, "tag output");
_Static_assert(offsetof(struct trans_ux_tag, ref) == 8, "target count");
_Static_assert(offsetof(struct trans_ux_tag, id) == 16, "ID pointer");
_Static_assert(offsetof(struct trans_ux_info, buffer) == 8, "info pointer");
_Static_assert(offsetof(struct trans_ux_info, size) == 16, "info size");
_Static_assert(TRANS_SCHED_GET_STATE == 0x80045401, "state");
_Static_assert(TRANS_SCHED_SET_STATE == 0x40045402, "set state");
_Static_assert(TRANS_SCHED_SET_PID == 0x40185403, "pid");
_Static_assert(TRANS_SCHED_SET_SCENE == 0x40045410, "scene");
_Static_assert(TRANS_SCHED_GET_SCENE == 0x80045411, "get scene");
_Static_assert(TRANS_SCHED_CONVERT == 0x40085412, "convert");
_Static_assert(TRANS_SCHED_SET_TARGET == 0x40185413, "target");
_Static_assert(TRANS_SCHED_GET_TAGS == 0x80185414, "tags");
_Static_assert(TRANS_SCHED_GET_INFO == 0x80185415, "info");
_Static_assert(TRANS_SCHED_DUMP == 0x5416, "dump");

int classify(const struct trans_ux_input *in, int runtime)
{
	return trans_ux_check(in, runtime);
}

__u64 budget(const struct trans_ux_input *in)
{
	return trans_ux_limit_ns(in);
}

__u32 wake(__u32 running, __u32 waking)
{
	return trans_wake(running, waking);
}

__u32 scene(__u32 state, __u32 command)
{
	return trans_scene_update(state, command);
}

__u32 convert(__u32 tags, __u32 command)
{
	return trans_convert(tags, command);
}

int valid_conversion(__u32 command)
{
	return trans_valid_conversion(command);
}

int valid_tag(__u32 tags)
{
	return trans_valid_tag(tags);
}

__u64 update(__u32 active, __u32 pending, __u32 tags)
{
	struct trans_tags old = { active, pending };
	struct trans_tags next = trans_set_tags(old, tags);

	return ((__u64)next.pending << 32) | next.active;
}

__u32 mark(__u32 active, __u32 command)
{
	return trans_abinder_mark(active, command);
}

int target(__u32 sender, __u32 uid)
{
	return trans_abinder_target(sender, uid);
}

__u32 inherit(const struct trans_ux_input *from, const struct trans_ux_input *to, __u32 depth)
{
	return trans_binder_sync(from, to, depth);
}

__u32 share(__u32 leader)
{
	return trans_abinder_share(leader);
}
