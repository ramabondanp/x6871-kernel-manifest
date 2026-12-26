// SPDX-License-Identifier: GPL-2.0-only
/* Host callbacks with deterministic alarm, I2C and runtime PM results. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#define CONFIG_USB_POWER_DELIVERY 1
#define IS_ENABLED(CONFIG_option) (CONFIG_option)
#define RT_MASK64(i) (1ULL << (i))
#define USEC_PER_SEC 1000000U
#define NSEC_PER_USEC 1000
#define ktime_set(s, ns) ((s) * 1000000000LL + (ns))
#define fallthrough __attribute__((fallthrough))
#define container_of(p, type, field) ((type *)((char *)(p) - offsetof(type, field)))
#define atomic_inc(p) (++*(p))
#define atomic_dec_if_positive(p) do { if (*(p) > 0) --*(p); } while (0)
#define atomic_read(p) (*(p))
#define mutex_lock(p) do { assert(!*(p)); *(p) = 1; } while (0)
#define mutex_trylock(p) (!*(p) && ++*(p))
#define mutex_unlock(p) do { assert(*(p)); *(p) = 0; } while (0)
#define lockdep_assert_held(p) assert(*(p))
#define spin_lock_irqsave(p, f) do { (f) = 0; mutex_lock(p); } while (0)
#define spin_unlock_irqrestore(p, f) do { assert(!(f)); mutex_unlock(p); } while (0)
#define wake_up(p) (++*(p))
#define PD_WARN_ON(b) assert(!(b))
#define TCPC_TIMER_DBG(...) ((void)0)
#define pd_check_rev30(port) ((port)->rev30)
#define tcpci_lock_typec(t) mutex_lock(&(t)->typec_lock)
#define tcpci_unlock_typec(t) mutex_unlock(&(t)->typec_lock)
#define CONFIG_USB_PD_WAIT_BC12 1
#define on_pe_timer_timeout(t, i) (++(t)->handled[i])
#define hrtimer_is_queued(p) (*(p))

typedef int64_t ktime_t;
/* IDs SP09 tcpc_class.ko: PD_TIMER_VDM_RESPONSE=16, TYPEC 38..55. */
enum {
	PD_TIMER_SENDER_RESPONSE = 7, PD_TIMER_VDM_RESPONSE = 16,
	PD_PE_TIMER_END_ID = 38,
	TYPEC_RT_TIMER_START_ID = PD_PE_TIMER_END_ID,
	TYPEC_RT_TIMER_LOW_POWER_MODE = 43, TYPEC_RT_TIMER_PE_IDLE = 44,
	TYPEC_RT_TIMER_PD_WAIT_BC12 = 45, TYPEC_TIMER_START_ID = 50, PD_TIMER_NR = 56
};
/* SP09 tcpc_class.ko .rodata+0x4818, 56 x u32 timeout dalam mikrodetik. */
static const struct { uint32_t tout; } tcpc_timer_desc[PD_TIMER_NR] = {
	{ 42000 }, { 60000 }, { 4700000 }, { 27000 }, { 784000 },
	{ 408000 }, { 470000 }, { 25000 }, { 100000 }, { 372000 },
	{ 120000 }, { 40000 }, { 100000 }, { 50000 }, { 42000 },
	{ 42000 }, { 24000 }, { 27000 }, { 650000 }, { 275000 },
	{ 660000 }, { 40000 }, { 20000 }, { 12600000 }, { 685000 },
	{ 1275000 }, { 40000 }, { 600000 }, { 80000 }, { 3000 },
	{ 125000 }, { 475000 }, { 50000 }, { 300000 }, { 10000 },
	{ 5000000 }, { 7000000 }, { 10000 }, { 35000 }, { 650000 },
	{ 2000000 }, { 50000 }, { 300000 }, { 500000 }, { 0 },
	{ 50000 }, { 0 }, { 25000 }, { 90000 }, { 660000 },
	{ 120000 }, { 10000 }, { 12000 }, { 1000 }, { 60000 }, { 300000 },
};
struct alarm { bool timer; };
struct pd_port { bool rev30; };
struct tcpc_timer { struct alarm alarm; struct tcpc_device *tcpc; bool en; };
struct tcpc_device {
	struct tcpc_timer tcpc_timer[PD_TIMER_NR];
	struct pd_port pd_port;
	uint64_t timer_tick;
	uint32_t typec_lpm_tout, io_time_diff;
	int suspend_pending, pending_event, timer_wait_que, handled[PD_TIMER_NR];
	int timer_lock, timer_tick_lock, typec_lock, access_lock;
	bool wait_bc12, pd_pe_running, pd_wait_pe_idle, pd_wait_pr_swap_complete;
	bool pd_hard_reset_event_pending;
	uint8_t typec_attach_new, pd_wait_bc12_count;
	int pd_failed_discard_pending, pd_wait_vbus_once, attached;
	struct { int warnings; } dev;
};

static int alarm_try_to_cancel(struct alarm *a)
{
	int queued = a->timer;

	a->timer = false;
	return queued;
}

static bool alarm_start_timer(struct alarm *a, ktime_t delay, bool relative)
{
	assert(relative);
	a->timer = delay > 0;
	return a->timer;
}

typedef uint8_t u8;
typedef int8_t s8;
typedef uint16_t u16;
#define THERMAL_TEMP_INVALID (-274000)
#define I2C_M_RD 1
#define dev_info(...) ((void)0)
#define thermal_zone_device_priv(z) ((z)->data)
#define subdrv_call(c, op, out) s5khm6sx_##op(&(c)->subctx, out)
#define pm_runtime_get_if_in_use(d) (*(d) > 0 ? ++*(d) : *(d))
#define pm_runtime_put(d) (--*(d))
struct i2c_client { int flags, adapter; };
struct i2c_msg { int addr, flags, len; u8 *buf; };
struct subdrv_ctx { struct i2c_client *i2c_client; u8 i2c_write_id; };
struct adaptor_ctx {
	struct subdrv_ctx subctx;
	bool is_streaming, is_i2c_bus_scp;
	int mutex, *dev;
};
struct thermal_zone_device { struct adaptor_ctx *data; };
static int raw, transfers, result = 2;

static int i2c_transfer(int adapter, struct i2c_msg *msg, int count)
{
	assert(count == 2 && msg[0].addr == 0x2d && msg[1].addr == 0x2d);
	assert(msg[0].len == 2 && msg[0].buf[0] == 1 && msg[0].buf[1] == 0x3a);
	assert(msg[1].len == 1 && msg[1].flags == I2C_M_RD);
	if (result == 2)
		*msg[1].buf = raw;
	transfers++;
	return result;
}

static void tcpc_typec_handle_timeout(struct tcpc_device *t, int id);

#include "tcpc-providers.h"
#include "callbacks.inc"

static void tcpc_typec_handle_timeout(struct tcpc_device *t, int id)
{
	assert(t->typec_lock);
	t->handled[id]++;
	if (id == TYPEC_RT_TIMER_PD_WAIT_BC12)
		pd_check_cc_attach(t);
}

static void expire_bc12(struct tcpc_device *t)
{
	struct alarm *alarm = &t->tcpc_timer[TYPEC_RT_TIMER_PD_WAIT_BC12].alarm;

	assert(alarm->timer && t->suspend_pending == 1);
	assert(tcpm_check_suspend_pending(t) == -EBUSY);
	alarm->timer = false;
	tcpc_timer_call(alarm, 0);
	assert(!t->suspend_pending && tcpm_check_suspend_pending(t) == -EBUSY);
}

static void check_attach(void)
{
	const int id = TYPEC_RT_TIMER_PD_WAIT_BC12;
	static const struct tadapter_ops ops = { .get_det_done = pca_tfcp_get_det_done };
	struct tcpc_device t = { .typec_attach_new = TYPEC_ATTACHED_SNK };

	t.tcpc_timer[id].tcpc = &t;
	assert(tcpc_timer_desc[id].tout == 50000);
	assert(pd_put_cc_attached_event(&t, t.typec_attach_new));
	t.wait_bc12 = true;
	t.typec_attach_new = TYPEC_ATTACHED_SRC;
	assert(pd_put_cc_attached_event(&t, t.typec_attach_new));
	assert(!queries && t.attached == 2);
	pd_put_cc_detached_event(&t);

	/* Late charger, read error, then known USB with TFCP still probing. */
	t.typec_attach_new = TYPEC_ATTACHED_SNK;
	assert(!pd_put_cc_attached_event(&t, t.typec_attach_new));
	charger.bound = true;
	charger.error = -EIO;
	expire_bc12(&t);
	tcpc_handle_timer_triggered(&t);
	charger.error = 0;
	charger.type = 1;
	adapter.bound = true;
	adapter.ops = &ops;
	expire_bc12(&t);
	tcpc_handle_timer_triggered(&t);
	assert(t.attached == 2 && t.pd_wait_bc12_count == 3);
	tfcp.det_done = true;
	expire_bc12(&t);
	tcpc_handle_timer_triggered(&t);
	assert(t.attached == 3 && t.pd_pe_running && !t.pd_wait_bc12_count);
	assert(!tcpm_check_suspend_pending(&t));
	pd_put_cc_detached_event(&t);

	/* No TFCP provider must not block a known USB type. */
	adapter.bound = false;
	assert(pd_put_cc_attached_event(&t, t.typec_attach_new));
	pd_put_cc_detached_event(&t);
	adapter.bound = true;
	adapter.ops = NULL;
	assert(pd_put_cc_attached_event(&t, t.typec_attach_new));
	pd_put_cc_detached_event(&t);
	adapter.ops = &ops;

	/* Unknown USB is bounded independently of TFCP. */
	charger.type = 0;
	t.typec_attach_new = TYPEC_ATTACHED_DBGACC_SNK;
	assert(!pd_put_cc_attached_event(&t, t.typec_attach_new));
	for (int i = 0; i < 20; i++) {
		assert(t.attached == 5);
		expire_bc12(&t);
		tcpc_handle_timer_triggered(&t);
	}
	assert(t.attached == 6 && !t.dev.warnings && !tcpm_check_suspend_pending(&t));
	pd_put_cc_detached_event(&t);

	tfcp.det_done = false;
	t.typec_attach_new = TYPEC_ATTACHED_SNK;
	assert(!pd_put_cc_attached_event(&t, t.typec_attach_new));
	for (int i = 0; i < 40; i++) {
		assert(t.attached == 6);
		expire_bc12(&t);
		tcpc_handle_timer_triggered(&t);
	}
	assert(t.attached == 7 && t.dev.warnings == 1 && !tcpm_check_suspend_pending(&t));
	pd_put_cc_detached_event(&t);

	/* Cancel an armed timer, then race a queued tick with reattach. */
	assert(!pd_put_cc_attached_event(&t, t.typec_attach_new));
	pd_put_cc_detached_event(&t);
	assert(!tcpm_check_suspend_pending(&t));
	assert(!pd_put_cc_attached_event(&t, t.typec_attach_new));
	expire_bc12(&t);
	pd_put_cc_detached_event(&t);
	assert(!pd_put_cc_attached_event(&t, t.typec_attach_new));
	tcpc_handle_timer_triggered(&t);
	assert(t.pd_wait_bc12_count == 1 && t.attached == 7);
	t.typec_attach_new = TYPEC_ATTACHED_SRC;
	expire_bc12(&t);
	tcpc_handle_timer_triggered(&t);
	assert(!t.pd_wait_bc12_count && t.attached == 7);
	assert(!tcpm_check_suspend_pending(&t) && !charger.refs && !adapter.dev.refs);
	puts("PASS TCPC BC1.2/TFCP, batas tunggu, cabut, ganti peran dan suspend");
}

static void check_timers(void)
{
	struct tcpc_device t = { .typec_lpm_tout = 15000 };
	int idle = TYPEC_RT_TIMER_PE_IDLE, lpm = TYPEC_RT_TIMER_LOW_POWER_MODE;
	int pd = PD_TIMER_VDM_RESPONSE;

	for (int i = 0; i < PD_TIMER_NR; i++)
		t.tcpc_timer[i].tcpc = &t;
	for (int i = 0; i < 1000; i++) {
		tcpc_enable_timer(&t, idle);
		assert(t.timer_tick == RT_MASK64(idle) && !t.suspend_pending);
		assert(tcpm_check_suspend_pending(&t) == -EBUSY);
		tcpc_handle_timer_triggered(&t);
		assert(t.handled[idle] == i + 1 && !tcpm_check_suspend_pending(&t));
	}
	tcpc_enable_timer(&t, pd);
	tcpc_enable_timer(&t, pd);
	assert(t.suspend_pending == 1 && tcpm_check_suspend_pending(&t) == -EBUSY);
	tcpc_enable_lpm_timer(&t, true);
	t.tcpc_timer[lpm].alarm.timer = false;
	tcpc_timer_call(&t.tcpc_timer[lpm].alarm, 0);
	tcpc_handle_timer_triggered(&t);
	assert(t.handled[lpm] == 1 && t.suspend_pending == 1);
	/* VDM_RESPONSE SP09 24000 us dikurangi I/O habis: delay nol. */
	t.io_time_diff = 24000;
	tcpc_enable_timer(&t, pd);
	assert(t.timer_tick == RT_MASK64(pd) && !t.suspend_pending);
	tcpc_handle_timer_triggered(&t);
	assert(t.handled[pd] == 1 && !tcpm_check_suspend_pending(&t));
	tcpc_enable_timer(&t, pd);
	assert(tcpc_disable_timer(&t, pd) == 1 && !t.suspend_pending);
	t.pending_event = 1;
	assert(tcpm_check_suspend_pending(&t) == -EBUSY);
	t.pending_event = 0;
	t.suspend_pending = 1; /* outstanding TCPC I/O */
	tcpc_enable_lpm_timer(&t, true);
	tcpc_reset_timer_range(&t, 0, PD_TIMER_NR);
	assert(t.suspend_pending == 1 && tcpm_check_suspend_pending(&t) == -EBUSY);
}

static void check_camera(void)
{
	struct i2c_client client = { 0 };
	int pm = 1, temp;
	struct adaptor_ctx ctx = { .subctx = { &client, 0x5a }, .dev = &pm };
	struct thermal_zone_device zone = { &ctx };

	assert(!imgsensor_get_temp(&zone, &temp) && temp == THERMAL_TEMP_INVALID);
	ctx.is_streaming = true;
	ctx.is_i2c_bus_scp = true;
	assert(!imgsensor_get_temp(&zone, &temp) && temp == THERMAL_TEMP_INVALID);
	ctx.is_i2c_bus_scp = false;
	ctx.mutex = 1;
	assert(!imgsensor_get_temp(&zone, &temp) && temp == THERMAL_TEMP_INVALID);
	ctx.mutex = 0;
#ifdef IMGSENSOR_USE_PM_FRAMEWORK
	pm = 0;
	assert(!imgsensor_get_temp(&zone, &temp) && temp == THERMAL_TEMP_INVALID);
	pm = 1;
#endif
	assert(!transfers);
	for (raw = 0; raw < 256; raw++) {
		/* SP09 imgsensor.ko, get_temp at .text+0x55998. */
		int degrees = raw < 97 ? raw : raw < 128 ? 97 :
			      raw < 227 ? -30 : (raw & 15) - 16;

		assert(!imgsensor_get_temp(&zone, &temp));
		assert(temp == degrees * 1000 && !ctx.mutex && pm == 1);
	}
	for (result = -1; result < 2; result++) {
		assert(imgsensor_get_temp(&zone, &temp) == (result < 0 ? result : -EIO));
		assert(temp == THERMAL_TEMP_INVALID && !ctx.mutex && pm == 1);
	}
}

int main(void)
{
	check_timers();
	check_attach();
	check_camera();
	puts("OK: TCPC, 1000 PE_IDLE, suhu S5KHM6SX 256 nilai dan kegagalan I2C");
	return 0;
}
