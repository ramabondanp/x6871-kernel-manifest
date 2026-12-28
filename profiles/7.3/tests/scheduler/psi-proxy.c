// SPDX-License-Identifier: GPL-2.0-only
/* A task in a memory stall blocks on a mutex whose owner sleeps, so proxy execution deactivates it. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/delay.h>
#include <linux/mutex.h>
#include <linux/psi.h>

#define ROUNDS 5

static DEFINE_MUTEX(lock);
static struct completion held, done;

static int owner_fn(void *unused)
{
	mutex_lock(&lock);
	complete(&held);
	msleep(50);
	mutex_unlock(&lock);
	return 0;
}

static int waiter_fn(void *unused)
{
	unsigned long flags;

	psi_memstall_enter(&flags);
	mutex_lock(&lock);
	mutex_unlock(&lock);
	pr_info("X6871 PSI flags=%#x\n", READ_ONCE(current->psi_flags));
	psi_memstall_leave(&flags);
	complete(&done);
	return 0;
}

static int __init t_init(void)
{
	struct task_struct *a, *b;

	for (int i = 0; i < ROUNDS; i++) {
		init_completion(&held);
		init_completion(&done);
		a = kthread_create(owner_fn, NULL, "psi-owner");
		b = kthread_create(waiter_fn, NULL, "psi-waiter");
		if (IS_ERR(a) || IS_ERR(b))
			return -ENOMEM;
		kthread_bind(a, 1);
		kthread_bind(b, 1);
		wake_up_process(a);
		wait_for_completion(&held);
		wake_up_process(b);
		wait_for_completion(&done);
		msleep(20);
	}
	pr_info("X6871 PSI done\n");
	return -ENODEV; /* Nothing to keep loaded. */
}
module_init(t_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PSI proxy execution test");
