// SPDX-License-Identifier: GPL-2.0-only
/* Uji host penantian kernel_pm 10 detik untuk commit, wakelock dan MML. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>

#define KERNEL_PM_SUSPEND 0
#define KERNEL_PM_RESUME 1
#define KERNEL_PM_SHUTDOWN 2
#define MTK_DRM_PM_WAIT_TIMEOUT 2500
#define ERESTARTSYS 512
#define atomic_read(p) (*(p))

typedef int atomic_t;
struct mtk_drm_kernel_pm {
	atomic_t status;
	int wq;
};

static int wait_calls, new_status = -1, wait_ret;

static int fake_wait(int *status, int timeout)
{
	wait_calls++;
	assert(timeout == MTK_DRM_PM_WAIT_TIMEOUT);
	if (new_status >= 0)
		*status = new_status;
	return wait_ret;
}

#define wait_event_interruptible_timeout(wq, cond, timeout) \
	fake_wait(&pm->status, timeout)

#include "drm_pm.inc"

static void reset(int status)
{
	wait_calls = 0;
	new_status = -1;
	wait_ret = 0;
}

int main(void)
{
	struct mtk_drm_kernel_pm pm;

	/* Resume normal: domain sudah siap atau bangun sebelum batas waktu. */
	reset(0);
	pm.status = KERNEL_PM_RESUME;
	assert(!mtk_drm_pm_wait_ready(&pm) && wait_calls == 0);
	assert(!mtk_drm_pm_wait_resume(&pm) && wait_calls == 0);

	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	new_status = KERNEL_PM_RESUME;
	wait_ret = 1;
	assert(!mtk_drm_pm_wait_ready(&pm) && wait_calls == 1);

	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	new_status = KERNEL_PM_RESUME;
	wait_ret = 1;
	assert(!mtk_drm_pm_wait_resume(&pm) && wait_calls == 1);

	/* Resume terlambat menjadi shutdown: commit boleh lanjut ke jalur shutdown. */
	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	new_status = KERNEL_PM_SHUTDOWN;
	wait_ret = 1;
	assert(!mtk_drm_pm_wait_ready(&pm) && wait_calls == 1);

	reset(0);
	pm.status = KERNEL_PM_SHUTDOWN;
	assert(!mtk_drm_pm_wait_ready(&pm) && wait_calls == 0);
	assert(mtk_drm_pm_wait_resume(&pm) == -EAGAIN && wait_calls == 0);

	/* Tidak datang: timeout harus mengembalikan error, bukan terus lanjut. */
	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	assert(mtk_drm_pm_wait_ready(&pm) == -EAGAIN && wait_calls == 1);
	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	assert(mtk_drm_pm_wait_resume(&pm) == -EAGAIN && wait_calls == 1);

	/* Sinyal: error diteruskan selama domain masih suspend. */
	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	wait_ret = -ERESTARTSYS;
	assert(mtk_drm_pm_wait_ready(&pm) == -ERESTARTSYS && wait_calls == 1);
	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	wait_ret = -ERESTARTSYS;
	assert(mtk_drm_pm_wait_resume(&pm) == -ERESTARTSYS && wait_calls == 1);

	/* Sinyal sesudah domain resume boleh lanjut karena daya tersedia. */
	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	new_status = KERNEL_PM_RESUME;
	wait_ret = -ERESTARTSYS;
	assert(!mtk_drm_pm_wait_ready(&pm) && wait_calls == 1);
	reset(0);
	pm.status = KERNEL_PM_SUSPEND;
	new_status = KERNEL_PM_RESUME;
	wait_ret = -ERESTARTSYS;
	assert(!mtk_drm_pm_wait_resume(&pm) && wait_calls == 1);

	puts("PASS DRM PM: normal, terlambat, timeout, sinyal, shutdown");
	return 0;
}
