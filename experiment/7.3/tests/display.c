// SPDX-License-Identifier: GPL-2.0-only
/* Host-only API doubles for RM69220. No device access. */
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <sys/types.h>
#include <stdio.h>
#include <string.h>
#include <stdbool.h>

typedef uint8_t u8;
typedef int64_t s64;
typedef void (*dcs_write_gce)(void *, void *, const void *, size_t);
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define CONFIG_PXLW_IRIS 1
#define IS_ENABLED(CONFIG_x) (CONFIG_x)
#define noinline
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x, y) ((x) = (y))
#define min(x, y) ((x) < (y) ? (x) : (y))
#define pr_info(...) do { if (0) printf(__VA_ARGS__); } while (0)
#define dev_warn(dev, ...) do { (void)(dev); pr_info(__VA_ARGS__); } while (0)
#define dev_err(dev, ...) dev_warn(dev, __VA_ARGS__)
#define CMDQ_US_TO_TICK(t) ((t) * 26)
#define CMDQ_GPR_R03 3
#define REGFLAG_DELAY 0xfffc
#define REGFLAG_UDELAY 0xfffb
#define REGFLAG_END_OF_TABLE 0xfffd
#define msleep(t) assert(!(t))
#define udelay(t) assert(!(t))
#define ET5904_RDIS 2

static int current_fps = 120, g_aod_enable, g_hbm_enable;
static unsigned int input_brightness, mapped_level, g_dim_enable, g_need_dim_enable;
static bool restore_dim_speed, aod_light_set;
static struct { unsigned int dimming_status; } panel_driver_status = { 100 };
typedef uint32_t u32;
struct device { const char *of_node; };
struct drm_panel { struct device *dev; };
struct kobject { int refs; };
struct kobj_attribute {
	struct { int mode; const char *name; } attr;
	ssize_t (*show)(struct kobject *kobj, struct kobj_attribute *attr, char *buf);
};
struct lcm {
	struct drm_panel panel;
	struct device *dev;
	struct kobject *tran_display;
	struct kobj_attribute doze_attr;
	u32 doze_backlight[4];
	bool vci_on, dvdd_on, hbm_en, hbm_wait;
	int vci_regulator, dvdd_regulator;
	s64 power_off_time;
};
#define panel_to_lcm(p) ((struct lcm *)(p))
static unsigned int words[32], count;

static void send(void *dsi, void *handle, const void *data, size_t len)
{
	const u8 *p = data;
	unsigned int w = 0;

	assert(count < ARRAY_SIZE(words) && len > 0 && len <= 4);
	while (len--)
		w = w * 256 + *p++;
	words[count++] = w;
}

static unsigned int iris_calls;

static int iris_conver_one_panel_cmd(u8 *dest, u8 *src, int len)
{
	assert(len > 0 && len <= 4);
	iris_calls++;
	memcpy(dest, src, len);
	return len;
}

static int cmdq_pkt_sleep(void *handle, unsigned int ticks, int reg)
{
	assert(handle && ticks == 910000 && reg == 3 && words[count - 1] == 0x8300);
	words[count++] = ticks;
	return 0;
}

static s64 now = 100000;
static int votes[2], fault;
#define ktime_get_boottime() now
#define ktime_us_delta(a, b) ((a) - (b))
static void usleep_range(s64 lo, s64 hi)
{
	assert(lo > 0 && hi == lo + 100);
	now += lo;
}
#define iris_is_chip_supported() true
#define iris_reset_off() assert(votes[0] == 1)
static int regulator_set_voltage(int rail, int lo, int hi)
{
	assert(lo == hi && lo == (rail ? 3000000 : 1254000));
	return fault == 1 + rail ? -EIO : 0;
}

static int regulator_enable(int rail)
{
	if (fault == 3 + rail)
		return -EIO;
	assert(!rail || votes[0]);
	assert(++votes[rail] == 1);
	return 0;
}

static int regulator_disable(int rail)
{
	if (fault == 5 + rail)
		return -EIO;
	assert(rail || !votes[1]);
	assert(--votes[rail] == 0);
	return 0;
}

struct regulator_desc { unsigned int enable_mask; };
struct regulator_dev {
	const struct regulator_desc *desc;
	unsigned int *id;
	int dev;
	void *regmap;
};
#define rdev_get_drvdata(d) ((d)->id)
static unsigned int rdis, writes;
static int regmap_update_bits(void *map, int reg, unsigned int mask, unsigned int val)
{
	assert(reg == 2);
	writes++;
	rdis = (rdis & ~mask) | (val & mask);
	return 0;
}
#define regmap_write(map, reg, val) regmap_update_bits(map, reg, 255, val)

#define CONFIG_TRANSSION_DOZE_BRIGHTNESS_SUPPORT 1
#define container_of(ptr, type, field) ((type *)((char *)(ptr) - offsetof(type, field)))
#define sysfs_emit(buf, ...) snprintf(buf, 128, __VA_ARGS__)
#define sysfs_attr_init(attr) ((void)(attr))
#define kernel_kobj NULL
#define mipi_dsi_dcs_write_gce send
#define of_device_is_compatible(node, name) (!strcmp(node, name))
#define mtk_dsi_doze_state(dsi) (*(dsi)->encoder.crtc->state)
struct cmdq_pkt;
struct drm_crtc { bool *state; };
struct mtk_dsi {
	bool doze_enabled;
	struct { struct drm_crtc *crtc; } encoder;
	struct drm_panel *panel;
};
struct mtk_panel_funcs {
	int (*set_aod_light_mode)(void *dsi, dcs_write_gce cb, void *handle, unsigned int level);
};
struct mtk_panel_ext { struct mtk_panel_funcs *funcs; };
static struct device panel_dev = { "rm69220,fhdp,dsi,vdo,dsc,csot,csot,144hz,x6871" };
static struct kobject display;
static u32 levels[] = { 3, 5, 7, 27 };
static int file_error;

static int of_property_read_u32_array(const char *node, const char *name, u32 *bl, size_t n)
{
	assert(node == panel_dev.of_node && !strcmp(name, "doze_backlight"));
	assert(n == ARRAY_SIZE(levels));
	memcpy(bl, levels, sizeof(levels));
	return 0;
}

static struct kobject *kobject_create_and_add(const char *name, struct kobject *parent)
{
	assert(!parent && !strcmp(name, "tran_display"));
	assert(!display.refs);
	display.refs++;
	return &display;
}

#define kobject_put(kobj) assert(--(kobj)->refs == 0)
#define sysfs_create_file(kobj, attr) \
	(assert((kobj)->refs == 1 && (attr)->mode == 0444), file_error)

#include "display.inc"

static void check_doze_levels(void)
{
	struct lcm ctx = { .dev = &panel_dev };
	struct kobj_attribute *attr = &ctx.doze_attr;
	static const char expected[] = "lcm_doze_backlight:3;5;7;27;";
	char buf[128];

	levels[0] = 4;
	assert(rm69220_register_doze_levels(&ctx) == -EINVAL && !display.refs);
	levels[0] = 3;
	file_error = -ENOMEM;
	assert(rm69220_register_doze_levels(&ctx) == -ENOMEM);
	assert(!ctx.tran_display && !display.refs);
	file_error = 0;
	assert(!rm69220_register_doze_levels(&ctx));
	assert(!strcmp(attr->attr.name, "lcm_doze_backlight") && attr->attr.mode == 0444);
	assert(attr->show(ctx.tran_display, attr, buf) == sizeof(expected) - 1);
	assert(!strcmp(buf, expected));
	kobject_put(ctx.tran_display);
}

static void check_power(void)
{
	struct lcm ctx = { .vci_regulator = 1 };
	struct regulator_desc desc = { 2 };
	unsigned int id = 0;
	struct regulator_dev dev = { .desc = &desc, .id = &id };

	for (fault = 1; fault <= 4; fault++) {
		assert(rm69220_power_on(&ctx) == -EIO);
		assert(!votes[0] && !votes[1]);
	}
	for (fault = 5; fault <= 6; fault++) {
		assert(!rm69220_power_on(&ctx));
		assert(!rm69220_power_on(&ctx));
		assert(rm69220_power_off(&ctx) == -EIO);
		assert(votes[0] && votes[1] == (fault == 6));
	}
	fault = 0;
	assert(!rm69220_power_off(&ctx));
	assert(!rm69220_power_off(&ctx));
	assert(!rm69220_power_on(&ctx));
	assert(now - ctx.power_off_time == 17000);
	assert(!rm69220_power_off(&ctx));
	assert(!votes[0] && !votes[1]);

	rdis = 0xa5;
	tran_ldo_set_discharge(&dev, true);
	tran_ldo_set_discharge(&dev, false);
	assert(!writes && rdis == 0xa5);
	for (id = 4; id <= 0x33; id += 0x33 - 4) {
		tran_ldo_set_discharge(&dev, true);
		assert(rdis == 0xa7);
		tran_ldo_set_discharge(&dev, false);
		assert(rdis == 0xa5);
	}
	dev.id = NULL;
	tran_ldo_set_discharge(&dev, true);
	assert(rdis == 15);
	tran_ldo_set_discharge(&dev, false);
	assert(!rdis);
}

/* Reproduce the ARM64 UMULH in the SP20 backlight callback. */
static unsigned int stock_level(unsigned int x)
{
	if (!x)
		return 0;
	if (x < 12)
		return 13;
	if (x > 4095)
		return 3315 + ((x - 4095) * 780 >> 10);
	return 13 + (((__uint128_t)(x - 12) * 3302 * 0x100d0a989bfebfULL) >> 64);
}

static void backlight(unsigned int x)
{
	count = 0;
	iris_calls = 0;
	assert(!lcm_setbacklight_cmdq(NULL, send, NULL, x));
	assert(iris_calls == count);
}

static void check_dimming(void)
{
	for (unsigned int mode = 1; mode <= 2; mode++) {
		unsigned int value = mode == 1 ? 0x20 : 0x06;

		panel_driver_status.dimming_status = mode;
		backlight(4095);
		assert(count == 8 && words[0] == 0xfe00 && words[1] == 0xf0aa13);
		assert(words[2] == (0xc800 | value) && words[3] == (0xd000 | value));
		assert(words[4] == (0xe000 | value) && words[5] == (0xe800 | value));
		assert(words[6] == 0x5328 && words[7] == 0x510cf3);
		assert(panel_driver_status.dimming_status == 100);
	}
	panel_driver_status.dimming_status = 0;
	backlight(1);
	assert(words[count - 2] == 0x5320 && words[count - 1] == 0x51000d);
	panel_driver_status.dimming_status = 100;
}

static void check_doze_wake(struct lcm *ctx, bool early_wake, bool fod)
{
	bool active = true;
	struct drm_crtc crtc = { .state = &active };
	struct mtk_dsi dsi = { .doze_enabled = true, .encoder.crtc = &crtc,
			       .panel = &ctx->panel };
	struct mtk_panel_funcs funcs = { .set_aod_light_mode = panel_set_aod_light_mode };
	struct mtk_panel_ext ext = { .funcs = &funcs };
	struct device other = { "other" };

	backlight(0);
	assert(!panel_doze_enable(&ctx->panel, NULL, send, ctx));
	ctx->panel.dev = &other;
	assert(!mtk_dsi_try_doze_backlight(&dsi, &ext, NULL, 12));
	ctx->panel.dev = &panel_dev;
	assert(!mtk_dsi_try_doze_backlight(&dsi, &ext, NULL, 0));
	assert(!mtk_dsi_try_doze_backlight(&dsi, NULL, NULL, 12));
	dsi.doze_enabled = false;
	assert(!mtk_dsi_try_doze_backlight(&dsi, &ext, NULL, 12));
	dsi.doze_enabled = true;
	funcs.set_aod_light_mode = NULL;
	assert(!mtk_dsi_try_doze_backlight(&dsi, &ext, NULL, 12));
	funcs.set_aod_light_mode = panel_set_aod_light_mode;
	count = iris_calls = 0;
	assert(mtk_dsi_try_doze_backlight(&dsi, &ext, NULL, 12));
	assert(count == 2 && words[0] == 0xfe00 && words[1] == 0x51003e);
	assert(!iris_calls && mapped_level == 62);

	if (fod) {
		assert(!panel_hbm_set_cmdq(&ctx->panel, NULL, send, ctx, true));
		assert(words[count - 1] == 0x83012e19);
		assert(!panel_hbm_set_cmdq(&ctx->panel, NULL, send, ctx, false));
	}
	active = false;
	if (!early_wake) {
		assert(!panel_doze_disable(&ctx->panel, NULL, send, ctx));
		dsi.doze_enabled = false;
	}
	assert(!mtk_dsi_try_doze_backlight(&dsi, &ext, NULL, 12));
	assert(!mtk_dsi_try_doze_backlight(&dsi, &ext, NULL, 1062));
	backlight(1062);
	assert(count && words[count - 1] == 0x51035e);
	if (early_wake) {
		unsigned int before = count;

		assert(!panel_doze_disable(&ctx->panel, NULL, send, ctx));
		assert(count == before);
	}
}

int main(void)
{
	struct lcm ctx = { 0 };

	check_power();
	check_doze_levels();
	check_doze_wake(&ctx, false, true);
	check_doze_wake(&ctx, true, true);
	check_doze_wake(&ctx, true, false);
	check_doze_wake(&ctx, false, false);
	for (unsigned int x = 0; x < 5120; x++) {
		unsigned int y = stock_level(x);
		unsigned int idx = (uint64_t)min(x, 4095U) * 255 * 0x100101 >> 32;
		const unsigned int *alpha = y < 248 ? brightness_mapped_to_alpha_low[y] :
			brightness_mapped_to_alpha_256[idx];

		backlight(x);
		assert(words[0] == 0xfe00 && words[count - 1] == (0x510000 | y));
		assert(!panel_hbm_set_cmdq(&ctx.panel, NULL, send, &ctx, true));
		assert(words[count - 1] == (0x83010000 | (y >= 3316 ? 0x7f1f :
							(alpha[0] << 8) | alpha[1])));
		assert(!panel_hbm_set_cmdq(&ctx.panel, NULL, send, &ctx, false));
		assert(words[count - 1] == 0x8300);
		assert(iris_calls + 4 == count);
	}
	backlight(UINT32_MAX);
	assert(words[count - 1] == 0x510fff);
	check_dimming();
	assert(!panel_doze_enable(&ctx.panel, NULL, send, &ctx));
	backlight(444);
	assert(count == 2 && words[0] == 0xfe00 && words[1] == 0x51016a);
	assert(!panel_hbm_set_cmdq(&ctx.panel, NULL, send, &ctx, true));
	assert(!panel_hbm_set_cmdq(&ctx.panel, NULL, send, &ctx, false));
	assert(words[count - 1] == 0x8300);
	backlight(445);
	assert(mapped_level == 363);
	assert(count == 5 && words[0] == 0xfe70 && words[1] == 0x0d03);
	assert(words[2] == 0xfe00 && words[3] == 0x5328 && words[4] == 0x51016b);
	assert(!panel_hbm_set_cmdq(&ctx.panel, NULL, send, &ctx, true));
	assert(words[count - 1] == 0x83012e19);
	assert(!panel_hbm_set_cmdq(&ctx.panel, NULL, send, &ctx, false));
	assert(words[count - 3] == 910000 && words[count - 1] == 0x5328);
	iris_calls = 0;
	assert(!panel_set_aod_light_mode(NULL, send, &ctx, 99));
	assert(words[count - 1] == 0x51003e);
	assert(!panel_set_aod_light_mode(NULL, send, &ctx, 100));
	assert(words[count - 1] == 0x510057);
	assert(!panel_set_aod_light_mode(NULL, send, &ctx, 299));
	assert(words[count - 1] == 0x510057);
	assert(!panel_set_aod_light_mode(NULL, send, &ctx, 300));
	assert(words[count - 1] == 0x510158 && !iris_calls);
	assert(!panel_doze_disable(&ctx.panel, NULL, send, &ctx));
	backlight(0);
	assert(words[0] == 0xfe70 && words[1] == 0x0d33);
	assert(words[count - 2] == 0x5320 && words[count - 1] == 0x510000);
	puts("PASS RM69220: 5120 brightness/HBM levels, doze sysfs, AOD, wake, power, RDIS");
	return 0;
}
