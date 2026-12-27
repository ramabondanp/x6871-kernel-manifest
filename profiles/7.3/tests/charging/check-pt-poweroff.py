#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji urutan pematian daya saat baterai habis dengan pt_check_power_off() asli."""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = "drivers/misc/mediatek/power_throttling/mtk_low_battery_throttling.c"
HARNESS = r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#define __used __attribute__((used))
#define pr_info(...) do { } while (0)
#define pr_emerg pr_info
#define LBAT_PMIC_MAX_LEVEL 3
#define INTR_1 0
#define KERNEL_POWER_OFF_CHARGING_BOOT 8
#define PM_SUSPEND_ON 0
#define HWPROT_ACT_SHUTDOWN 1
struct lbat_intr_tbl { unsigned int lt_lv; };
struct lbat_thd_tbl { int thd_volts_size; struct lbat_intr_tbl *lbat_intr_info; };
struct tag_bootmode { unsigned int bootmode; };
struct lbat_thl_priv {
	struct tag_bootmode *tag;
	struct lbat_thd_tbl lbat_thd[1][1];
	unsigned int temp_reg_stage, cur_thl_lv, lvsys_volt_size;
};
static struct lbat_thl_priv *lbat_data;
static int vbat_thd_enable = 1;
int pm_suspend_target_state;
static char jejak[32];
static void __used ksys_sync_helper(void) { strcat(jejak, "s"); }
static void __used orderly_poweroff(bool force) { (void)force; strcat(jejak, "o"); }
static void __used __hw_protection_trigger(const char *r, int ms, int act)
{
	assert(!strcmp(r, "Power Off by PT") && ms == 10000 && act == HWPROT_ACT_SHUTDOWN);
	strcat(jejak, "h");
}
%s
static void ulang(int n, unsigned int level)
{
	lbat_data->cur_thl_lv = level;
	while (n--)
		pt_check_power_off();
}
int main(void)
{
	struct lbat_intr_tbl info[4] = { {0}, {1}, {2}, {3} };
	struct tag_bootmode tag = { 0 };
	struct lbat_thl_priv p = { .tag = &tag, .lbat_thd = { { { 4, info } } } };

	lbat_data = &p;
	ulang(3, 3);
	assert(!*jejak);
	ulang(1, 2);	/* tegangan pulih, hitungan diulang */
	ulang(3, 3);
	assert(!*jejak);
	ulang(1, 3);
	if (strcmp(jejak, "sh")) {
		printf("GAGAL urutan pematian: %s\n", jejak);
		return 1;
	}
	ulang(1, 0);
	*jejak = 0;
	pm_suspend_target_state = 3;
	ulang(4, 3);
	assert(!strcmp(jejak, "h"));
	ulang(1, 0);
	*jejak = 0;
	tag.bootmode = KERNEL_POWER_OFF_CHARGING_BOOT;
	ulang(8, 3);
	assert(!*jejak);
	puts("PASS PT: sinkron sebelum pematian; suspend; pulih; mode pengisian");
	return 0;
}
'''


def main():
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-pt-poweroff.py SUMBER_DEVICE")
    source = (Path(sys.argv[1]) / SOURCE).read_text()
    func = re.search(r"^static int __used pt_check_power_off\(void\)\n\{.*?^\}", source, re.M | re.S)
    if not func:
        sys.exit("pt_check_power_off() tidak ditemukan")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "pt.c").write_text(HARNESS.replace("%s\n", func[0] + "\n", 1))
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-fsanitize=undefined", "-fno-sanitize-recover=all",
                        root / "pt.c", "-o", root / "pt"], check=True)
        sys.exit(subprocess.run([root / "pt"]).returncode)


if __name__ == "__main__":
    main()
