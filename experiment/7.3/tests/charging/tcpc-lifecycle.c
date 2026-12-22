// SPDX-License-Identifier: GPL-2.0-only
/* Uji host pelepasan referensi TCPC dan pembersihan rt_pd_manager. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>

#define IS_ENABLED(x) (x)
#define CONFIG_USB_POWER_DELIVERY 1
#define CONFIG_USB_PD_REV30 1
#define TCP_NOTIFY_TYPE_ALL 0xff
#define ERR_PTR(e) ((void *)(long)(e))
#define IS_ERR_OR_NULL(x) (!(x) || (unsigned long)(x) >= (unsigned long)-4095)

struct workqueue_struct { int id; };
struct delayed_work { int id; };
struct notifier_block { void *notifier_call; };
struct power_supply { int id; };
struct device { int id; };
struct tcpc_device {
	bool cleanup_done;
	struct delayed_work event_init_work, tx_pending_work, bat_update_work;
	struct notifier_block bat_nb;
	struct power_supply *bat_psy;
	bool bat_nb_registered;
	int event_wait_que, tx_wait_que, resume_wait_que;
	struct workqueue_struct *evt_wq;
	struct device dev;
};
struct pe_data { bool explicit_contract; };
struct pd_port { struct pe_data pe_data; };
struct tcpc { int id; };
struct typec_port { int id; };
struct typec_mux { int id; };
struct pd_nb { struct notifier_block nb; int id; };
struct rt_pd_manager_data {
	int nr_port;
	struct tcpc **tcpc;
	struct typec_port **typec_port;
	struct typec_mux **mux;
	struct pd_nb *pd_nb;
};

static bool battery_pending;
static int cancelled[3], event_deinit, timer_deinit, wake_calls;
static int unreg_nb, put_psy, destroyed_wq, wakeup_off;
static int hard_reset_recovery, first_cmd, snk_eval;
static int unreg_calls, typec_unreg, mux_put;

static void cancel_delayed_work_sync(struct delayed_work *work)
{
	cancelled[work->id]++;
	if (work->id == 2)
		battery_pending = false;
}

static void power_supply_unreg_notifier(struct notifier_block *nb)
{
	assert(nb);
	/* Final notification just before unregister completes. */
	battery_pending = true;
	unreg_nb++;
}

static void power_supply_put(struct power_supply *psy)
{
	assert(psy && !battery_pending);
	put_psy++;
}

static void tcpci_event_deinit(struct tcpc_device *tcpc)
{
	assert(tcpc);
	event_deinit++;
}

static void tcpci_timer_deinit(struct tcpc_device *tcpc)
{
	assert(tcpc);
	timer_deinit++;
}

static void wake_up_interruptible_all(int *queue)
{
	assert(queue);
	wake_calls++;
}

static void destroy_workqueue(struct workqueue_struct *wq)
{
	assert(wq);
	destroyed_wq++;
}

static void device_init_wakeup(struct device *dev, bool enable)
{
	assert(dev);
	if (!enable)
		wakeup_off++;
}

static void pd_handle_hard_reset_recovery(struct pd_port *pd_port)
{
	(void)pd_port;
	hard_reset_recovery++;
}

static void pd_handle_first_pd_command(struct pd_port *pd_port)
{
	(void)pd_port;
	first_cmd++;
}

static void pd_dpm_snk_evaluate_caps(struct pd_port *pd_port)
{
	(void)pd_port;
	snk_eval++;
}

static int unregister_tcp_dev_notifier(struct tcpc *tcpc,
				       struct notifier_block *nb, int flags)
{
	assert(tcpc && nb && flags == TCP_NOTIFY_TYPE_ALL);
	unreg_calls++;
	nb->notifier_call = NULL;
	return 0;
}

static void typec_unregister_port(struct typec_port *port)
{
	assert(!IS_ERR_OR_NULL(port));
	typec_unreg++;
}

static void typec_mux_put(struct typec_mux *mux)
{
	assert(!IS_ERR_OR_NULL(mux));
	mux_put++;
}

#include "lifecycle.inc"

static void check_cleanup(void)
{
	struct tcpc_device first = {
		.bat_nb_registered = true,
		.bat_psy = (struct power_supply *)1,
		.evt_wq = (struct workqueue_struct *)1,
		.event_init_work.id = 0,
		.tx_pending_work.id = 1,
		.bat_update_work.id = 2,
	};
	struct tcpc_device second = { 0 };
	struct tcpc_device done = { .cleanup_done = true };

	tcpc_device_cleanup(&first);
	assert(cancelled[0] == 1 && cancelled[1] == 1 && cancelled[2] == 1);
	assert(unreg_nb == 1 && put_psy == 1 && event_deinit == 1 && timer_deinit == 1);
	assert(wake_calls == 3);
	assert(destroyed_wq == 1 && wakeup_off == 1);
	assert(!first.bat_nb_registered && !first.bat_psy && !first.evt_wq &&
	       first.cleanup_done);
	tcpc_device_cleanup(&first);
	assert(unreg_nb == 1 && put_psy == 1 && event_deinit == 1 && timer_deinit == 1);
	assert(destroyed_wq == 1 && wakeup_off == 1);

	second.event_init_work.id = 0;
	second.tx_pending_work.id = 1;
	second.bat_update_work.id = 2;
	tcpc_device_cleanup(&second);
	assert(unreg_nb == 1 && put_psy == 1);
	assert(event_deinit == 2 && timer_deinit == 2 && wake_calls == 6);
	assert(destroyed_wq == 1 && wakeup_off == 2);
	assert(second.cleanup_done);

	tcpc_device_cleanup(&done);
	assert(event_deinit == 2 && timer_deinit == 2 && wake_calls == 6);
	tcpc_device_cleanup(NULL);
}

static void check_pd_contract(void)
{
	struct pd_port port = { .pe_data = { .explicit_contract = true } };

	pe_snk_evaluate_capability_entry(&port);
	assert(port.pe_data.explicit_contract);
	assert(hard_reset_recovery == 1 && first_cmd == 1 && snk_eval == 1);
}

static void check_rt_pd_manager(void)
{
	struct typec_port port0 = { 0 }, port2 = { 2 };
	struct typec_mux mux0 = { 0 }, mux2 = { 2 };
	struct tcpc tcpc0 = { 0 }, tcpc2 = { 2 }, tcpc3 = { 3 };
	struct tcpc *tcpc[4] = { &tcpc0, NULL, &tcpc2, &tcpc3 };
	struct typec_port *ports[4] = { &port0, NULL, &port2, ERR_PTR(-EINVAL) };
	struct typec_mux *muxes[4] = { &mux0, NULL, &mux2, ERR_PTR(-EINVAL) };
	struct pd_nb nb[4] = {
		{ .nb = { .notifier_call = (void *)1 }, .id = 0 },
		{ .id = 1 },
		{ .nb = { .notifier_call = (void *)2 }, .id = 2 },
		{ .nb = { .notifier_call = (void *)3 }, .id = 3 },
	};
	struct rt_pd_manager_data rpmd = {
		.nr_port = 4, .tcpc = tcpc, .typec_port = ports,
		.mux = muxes, .pd_nb = nb,
	};

	rt_pd_manager_remove_helper(&rpmd);
	assert(unreg_calls == 3 && typec_unreg == 2 && mux_put == 2);
	assert(!nb[0].nb.notifier_call && !nb[2].nb.notifier_call &&
	       !nb[3].nb.notifier_call);
	assert(!ports[0] && !ports[2] && IS_ERR_OR_NULL(ports[3]) && !muxes[0] &&
	       !muxes[2] && IS_ERR_OR_NULL(muxes[3]));
	rt_pd_manager_remove_helper(&rpmd);
	assert(unreg_calls == 3 && typec_unreg == 2 && mux_put == 2);
}

int main(void)
{
	check_cleanup();
	check_pd_contract();
	check_rt_pd_manager();
	puts("PASS TCPC: kontrak PD, cleanup idempoten, rt_pd_manager parsial");
	return 0;
}
