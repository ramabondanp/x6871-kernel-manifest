// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#define TASK_COMM_LEN 16
struct task {
	char comm[TASK_COMM_LEN];
	struct task *group_leader;
};

static struct task leader;
static struct task caller = { .group_leader = &leader };
static struct task *current = &caller;
static int uid;

#define __ro_after_init
#define current_euid() uid
#define uid_eq(x, y) ((x) == (y))
#define KUIDT_INIT(x) (x)
#define get_task_comm(buf, task) memcpy(buf, (task)->comm, sizeof(buf))
#define str_has_prefix(s, p) (!strncmp(s, p, sizeof(p) - 1))
#define pr_info_once printf
#include "compat.inc"

int main(int argc, char **argv)
{
	char release[65], expected[65];
	int i;

	assert(argc == 2 && strlen(argv[1]) < sizeof(release));
	assert(vintf_uname_compat);
	assert(strstr(argv[1], "-android18-0-"));
	for (i = 0; i < 32; i++) {
		vintf_uname_compat = i & 1;
		uid = i & 2 ? 1000 : 0;
		strcpy(leader.comm, i & 4 ? "system_server" : "other");
		strcpy(caller.comm, i & 8 ? "ActivityManager" : "main");
		strcpy(release, i & 16 ? argv[1] : "7.3.5-android17-0-test");
		strcpy(expected, release);
		if (i == 31)
			*strchr(expected, '-') = '+';
		compat_vintf_release(release);
		assert(!strcmp(release, expected));
	}
	return 0;
}
