// SPDX-License-Identifier: GPL-2.0-only
/* Host-only model of the Iris5 output switch. No device access. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

typedef uint32_t u32;

#define IRIS_LOGI(...) do { } while (0)
#define IRIS_LOGD IRIS_LOGI
#define IRIS_LOGE IRIS_LOGI
#define FRAME_US 8333
#define BLANK_US 200

enum { PARAM_NONE, PARAM_EMPTY, PARAM_PARSED, PARAM_PREPARED, PARAM_LIGHTUP };
enum { IRIS_IP_SYS, IRIS_EXIT_ANALOG_BYPASS };

struct iris_cfg { int valid; bool iris_i2c_switch; };

static struct iris_cfg cfg = { PARAM_LIGHTUP, true };
static u32 now, ready_at, switch_at, switch_delay, flush_pending, i2c_sent, dsi_sent, lost;

static struct iris_cfg *iris_get_cfg(void) { return &cfg; }
static void udelay(u32 us) { now += us; }
static void usleep_range(u32 min, u32 max) { now += min; }
static void mdelay(u32 ms) { now += ms * 1000; }
static void iris_send_one_wired_cmd(int cmd) { }

static void leave(void)
{
	/* The chip drops a command that arrives before its receiver is ready. */
	if (now < ready_at || flush_pending)
		lost++;
	else
		switch_at = now + switch_delay;
}

static int iris_send_ipopt_cmds(int ip, int opt)
{
	assert(opt == 5);
	dsi_sent++;
	/* The sender waits for the end of the frame and stops the stream. */
	if (cfg.valid > PARAM_PARSED)
		now += (FRAME_US - now % FRAME_US) % FRAME_US;
	leave();
	return 0;
}

static int iris_send_ipopt_cmds_i2c(int ip, int opt)
{
	assert(opt == 5);
	i2c_sent++;
	leave();
	return 0;
}

static int iris_i2c_conver_ocp_read(u32 *buf, u32 len, bool burst)
{
	now += 100;
	buf[0] = (now >= ready_at ? 0x10 : 0) | (flush_pending ? 0x10000000 : 0);
	return 0;
}

static int iris_i2c_single_conver_ocp_write(u32 *buf, u32 len)
{
	if (buf[1] & 0x01000000)
		flush_pending = 0;
	return 0;
}

static int iris_check_abyp_ready(void) { return !switch_at || now < switch_at; }

#include "iris-abyp.inc"

static int leave_bypass(u32 start, u32 ready, u32 flush, u32 delay)
{
	now = start;
	ready_at = start + ready;
	flush_pending = flush;
	switch_delay = delay;
	switch_at = i2c_sent = dsi_sent = lost = 0;
	return _iris_exit_abyp(false, 1);
}

int main(void)
{
	int torn = 0, runs = 0, fails = 0;

#define CHECK(name, cond) do { \
	if (!(cond)) { \
		fails++; \
		printf("iris-abyp: GAGAL %s\n", name); \
	} \
} while (0)

	/* The output may only change between two frames. */
	for (u32 t = FRAME_US; t < 2 * FRAME_US; t += 97, runs++) {
		assert(!leave_bypass(t, 0, 0, 0));
		torn += switch_at % FRAME_US > BLANK_US;
	}
	if (torn)
		printf("iris-abyp: keluaran berpindah di tengah frame %d dari %d\n", torn, runs);
	CHECK("batas frame", !torn);

	CHECK("penerima belum siap", !leave_bypass(FRAME_US, 500, 0, 0) && !lost);
	CHECK("flush tertunda", !leave_bypass(FRAME_US, 0, 1, 0) && !lost);
	CHECK("perpindahan lambat", !leave_bypass(FRAME_US, 0, 0, 100000));
	CHECK("chip tidak menjawab", leave_bypass(FRAME_US, 0, 0, 1000000) == 1);

	/* No stream yet while the panel is being prepared. */
	cfg.valid = PARAM_PARSED;
	CHECK("penyiapan panel", !leave_bypass(FRAME_US, 0, 0, 0) && i2c_sent == 1 && !dsi_sent);
	cfg.iris_i2c_switch = false;
	CHECK("tanpa I2C", !leave_bypass(FRAME_US, 0, 0, 0) && dsi_sent == 1 && !i2c_sent);
	if (!fails)
		puts("iris-abyp: ok");
	return !!fails;
}
