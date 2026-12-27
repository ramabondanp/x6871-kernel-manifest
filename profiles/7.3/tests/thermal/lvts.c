// SPDX-License-Identifier: GPL-2.0-only
/* Run the MT6895 LVTS setup against fake registers. No sensor is modelled. */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint32_t u32;
typedef uint64_t u64;
#define __iomem
#define BIT(n) (1U << (n))
#define GENMASK(h, l) ((~0U >> (31 - (h))) & (~0U << (l)))
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define GFP_KERNEL 0
#define ENOMEM 12
#define dev_info(dev, ...) do { (void)(dev); if (0) printf(__VA_ARGS__); } while (0)
#define dev_err dev_info
#define udelay(n) do { } while (0)
#define devm_kcalloc(dev, n, size, flags) calloc(n, size)

struct device;
struct clk;
struct reset_control;
struct thermal_zone_device;
struct platform_device;
struct mutex { int unused; };
struct list_head { void *next, *prev; };

#include "lvts-defs.inc"

static const struct {
	unsigned int num, sensor[4], input[4];
} stock[] = {
#include "lvts-stock.inc"
};

#define NUM_TC 8
static unsigned int tssel[NUM_TC], selected, point[NUM_TC], failures;
static char regs[2][0x1000];

static void check(bool ok, const char *what, unsigned int tc, unsigned int j,
		  unsigned int got, unsigned int want)
{
	if (ok)
		return;
	printf("GAGAL %s: kontroler %u titik %u, port %#x, stock %#x\n", what, tc, j, got, want);
	failures++;
}

static struct lvts_data *active;
static void writel(unsigned int value, char *addr)
{
	for (unsigned int i = 0; i < active->num_tc; i++) {
		struct lvts_data *lvts_data = active;

		if (addr == GET_BASE_ADDR(i) + LVTSTSSEL_0)
			tssel[i] = value;
	}
}

static void set_polling_speed(struct lvts_data *lvts_data, unsigned int i) { }
static void set_hw_filter(struct lvts_data *lvts_data, unsigned int i) { }

#define RCK_SELECT (DEVICE_WRITE | RG_TSV2F_CTRL_5 << 8)
static void lvts_write_device(struct lvts_data *lvts_data, unsigned int data, int i)
{
	if ((data & ~0xffU) != (unsigned int)RCK_SELECT || (data & 0x10))
		return;
	selected = data & 0xf;
	check(selected == stock[i].input[point[i]], "kalibrasi", i, point[i], selected,
	      stock[i].input[point[i]]);
	point[i]++;
}

/* The count identifies the physical input that was selected. */
static unsigned int lvts_read_device(struct lvts_data *lvts_data, unsigned int reg, int i)
{
	return 1000 + i * 16 + selected;
}

#define readl_poll_timeout(addr, val, cond, delay, timeout) \
	({ (void)(addr); (val) = 0; (cond) ? 0 : -1; })

#include "lvts-funcs.inc"

int main(void)
{
	struct power_domain domain[2] = { { .base = regs[0] }, { .base = regs[1] } };
	unsigned int count_r[MT6895_NUM_TS], count_rc[NUM_TC], checked = 0;
	struct lvts_data data = {
		.num_tc = ARRAY_SIZE(mt6895_tc_settings), .tc = mt6895_tc_settings,
		.num_sensor = MT6895_NUM_TS, .domain = domain,
		.cal_data = { .count_r = count_r, .count_rc = count_rc },
	};

	active = &data;
	if (data.num_tc != NUM_TC || ARRAY_SIZE(stock) != NUM_TC)
		return 1;
	for (unsigned int i = 0; i < MT6895_NUM_TS; i++)
		count_r[i] = 1 << 14;
	for (unsigned int i = 0; i < NUM_TC; i++)
		count_rc[i] = 1000 + i * 16;

	init_controller_v4(&data);
	if (mt6895_device_read_count_rc_n(&data))
		return 1;
	for (unsigned int i = 0; i < NUM_TC; i++) {
		const struct tc_settings *tc = &mt6895_tc_settings[i];

		check(tc->num_sensor == stock[i].num && point[i] == stock[i].num, "jumlah", i, 0,
		      tc->num_sensor, stock[i].num);
		for (unsigned int j = 0; j < stock[i].num; j++, checked++) {
			unsigned int got = tssel[i] >> (8 * j) & 0xff;
			unsigned int id = stock[i].sensor[j], want = 1000 + i * 16 + stock[i].input[j];

			check(got == 0x10 + stock[i].input[j], "LVTSTSSEL", i, j, got,
			      0x10 + stock[i].input[j]);
			check(tc->sensor_map[j] == id, "sensor", i, j, tc->sensor_map[j], id);
			check(data.cal_data.efuse_data[id] == want, "hitungan", i, j,
			      data.cal_data.efuse_data[id], want);
		}
	}
	free(data.cal_data.count_rc_now);
	free(data.cal_data.efuse_data);
	if (failures || checked != MT6895_NUM_TS)
		return 1;
	printf("PASS LVTS MT6895: %u sensor cocok dengan stock\n", checked);
	return 0;
}
