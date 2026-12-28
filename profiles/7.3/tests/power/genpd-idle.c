// SPDX-License-Identifier: GPL-2.0-only
/* Register a domain that is on at boot, like mtk-scpsys, and idle its only device. */
#include <linux/delay.h>
#include <linux/module.h>
#include <linux/platform_device.h>
#include <linux/pm_domain.h>
#include <linux/pm_runtime.h>
#include "scpsys-flags.h"

static int offs;

static int domain_off(struct generic_pm_domain *genpd)
{
	offs++;
	return 0;
}

static int domain_on(struct generic_pm_domain *genpd)
{
	return 0;
}

static struct generic_pm_domain domain = {
	.name = "x6871-test",
	.power_off = domain_off,
	.power_on = domain_on,
	.flags = SCPSYS_FLAGS,
};

static int __init genpd_idle_init(void)
{
	struct platform_device *pdev;
	int ret;

	ret = pm_genpd_init(&domain, NULL, false);
	if (ret)
		return ret;
	pdev = platform_device_register_simple("x6871-idle", -1, NULL, 0);
	if (IS_ERR(pdev))
		return PTR_ERR(pdev);
	ret = pm_genpd_add_device(&domain, &pdev->dev);
	if (!ret) {
		pm_runtime_enable(&pdev->dev);
		ret = pm_runtime_resume_and_get(&pdev->dev);
		pm_runtime_put_sync(&pdev->dev);
		msleep(100);
	}
	pr_info("X6871 GENPD ret=%d off=%d status=%s\n", ret, offs,
		domain.status == GENPD_STATE_OFF ? "off" : "on");
	/* The machine powers off next, so the domain is not torn down. */
	return 0;
}
module_init(genpd_idle_init);
MODULE_DESCRIPTION("X6871 idle power domain check");
MODULE_LICENSE("GPL");
