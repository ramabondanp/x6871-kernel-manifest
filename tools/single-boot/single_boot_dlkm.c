// SPDX-License-Identifier: GPL-2.0-only
/*
 * Marker module placed at the end of /lib/modules/modules.load on
 * single-boot images. Once first-stage init finishes loading all
 * vendor_boot modules and loads this module, kernel/module/single_boot.c
 * runs the 2-phase DLKM loader before switch_root.
 */

#include <linux/init.h>
#include <linux/module.h>

static int __init single_boot_dlkm_init(void)
{
	return 0;
}

module_init(single_boot_dlkm_init);
MODULE_DESCRIPTION("Generic single-boot DLKM loader trigger");
MODULE_LICENSE("GPL");
