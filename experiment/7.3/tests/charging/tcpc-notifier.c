// SPDX-License-Identifier: GPL-2.0-only
/* Inject failures in each wrapper and tracking allocation. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#define GFP_KERNEL 0
#define BIT(i) (1U << (i))
#define TCP_NOTIFY_IDX_NR 4
#define TCP_NOTIFY_TYPE_ALL (BIT(TCP_NOTIFY_IDX_NR) - 1)
#define mutex_lock(x) ((void)0)
#define mutex_unlock(x) ((void)0)
#define container_of(p, t, f) ((t *)((char *)(p) - offsetof(t, f)))
#define devm_kfree(dev, p) free(p)

struct notifier_block {
	int (*notifier_call)(struct notifier_block *, unsigned long, void *);
	struct notifier_block *next;
};

struct tcpc_device {
	int dev;
	struct tcpc_managed_res *mr_head;
	struct notifier_block *evt_nh[TCP_NOTIFY_IDX_NR];
};

static int allocation, fail;

static void *devm_kzalloc(void *dev, size_t size, int flags)
{
	return ++allocation == fail ? NULL : calloc(1, size);
}

static int srcu_notifier_chain_register(struct notifier_block **head,
					struct notifier_block *nb)
{
	nb->next = *head;
	*head = nb;
	return 0;
}

static int srcu_notifier_chain_unregister(struct notifier_block **head,
					  struct notifier_block *nb)
{
	while (*head && *head != nb)
		head = &(*head)->next;
	if (!*head)
		return -ENOENT;
	*head = nb->next;
	return 0;
}

#include "notifier.inc"

int main(void)
{
	struct tcpc_device port = { 0 };
	struct notifier_block first = { 0 }, second = { 0 };
	struct notifier_block *saved[TCP_NOTIFY_IDX_NR];
	int i, ret;

	assert(!register_tcp_dev_notifier(&port, &first, TCP_NOTIFY_TYPE_ALL));
	for (i = 0; i < TCP_NOTIFY_IDX_NR; i++)
		saved[i] = port.evt_nh[i];
	for (fail = 1; fail <= 2 * TCP_NOTIFY_IDX_NR; fail++) {
		allocation = 0;
		ret = register_tcp_dev_notifier(&port, &second, TCP_NOTIFY_TYPE_ALL);
		assert(ret == -ENOMEM);
		for (i = 0; i < TCP_NOTIFY_IDX_NR; i++)
			assert(port.evt_nh[i] == saved[i]);
	}
	fail = 0;
	assert(!register_tcp_dev_notifier(&port, &second, BIT(1) | BIT(3)));
	assert(!unregister_tcp_dev_notifier(&port, &second, BIT(1) | BIT(3)));
	assert(!unregister_tcp_dev_notifier(&port, &first, TCP_NOTIFY_TYPE_ALL));
	assert(!port.mr_head);
	for (i = 0; i < TCP_NOTIFY_IDX_NR; i++)
		assert(!port.evt_nh[i]);
	return 0;
}
