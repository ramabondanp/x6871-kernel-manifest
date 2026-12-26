/* SPDX-License-Identifier: GPL-2.0-only */
/* Host substitutes for the two providers and downstream event queue. */
#include <string.h>

enum {
	TYPEC_ATTACHED_SNK = 1, TYPEC_ATTACHED_SRC = 2, TYPEC_ATTACHED_DBGACC_SNK = 5,
	POWER_SUPPLY_USB_TYPE_UNKNOWN = 0, POWER_SUPPLY_PROP_USB_TYPE,
	PD_EVT_HW_MSG, PD_HW_CC_ATTACHED, PD_WAIT_VBUS_DISABLE, PD_PENDING_NONE
};

struct power_supply { bool bound; int error, type, refs; };
struct device { int refs; };
struct tadapter_device;
struct tadapter_ops { int (*get_det_done)(struct tadapter_device *, bool *); };
struct tadapter_device {
	struct device dev;
	bool bound;
	int ops_lock;
	const struct tadapter_ops *ops;
};
struct pca_tfcp_info { bool det_done; };
static struct pca_tfcp_info tfcp;
union power_supply_propval { int intval; };
struct pd_event { int event_type, msg, msg_sec; void *pd_msg; };
static struct power_supply charger;
static struct tadapter_device adapter;
static int queries;

#define IS_ERR_OR_NULL(p) (!(p))
#define dev_warn_ratelimited(dev, ...) (++(dev)->warnings)
#define tcpci_notify_hard_reset_state(...) ((void)0)
#define __pd_event_buf_reset(...) ((void)0)
#define __pd_put_hw_event(...) ((void)0)

static bool __pd_put_free_event(struct tcpc_device *t, struct pd_event *e)
{
	assert(t->access_lock && e->msg == PD_HW_CC_ATTACHED);
	assert(e->msg_sec == t->typec_attach_new);
	assert(t->pd_pe_running == (e->msg_sec == TYPEC_ATTACHED_SNK ||
				    e->msg_sec == TYPEC_ATTACHED_DBGACC_SNK ||
				    e->msg_sec == TYPEC_ATTACHED_SRC));
	t->attached++;
	return true;
}

static struct power_supply *power_supply_get_by_name(const char *name)
{
	assert(!strcmp(name, "charger") && !charger.refs);
	queries++;
	if (!charger.bound)
		return NULL;
	charger.refs++;
	return &charger;
}

static int power_supply_get_property(struct power_supply *p, int prop,
				     union power_supply_propval *v)
{
	assert(p->refs == 1 && prop == POWER_SUPPLY_PROP_USB_TYPE);
	v->intval = p->type;
	return p->error;
}

static void power_supply_put(struct power_supply *p)
{
	assert(p->refs == 1);
	p->refs--;
}

static struct tadapter_device *get_tadapter_by_name(const char *name)
{
	assert(!strcmp(name, "tfcp_adapter") && !adapter.dev.refs);
	queries++;
	if (!adapter.bound)
		return NULL;
	adapter.dev.refs++;
	return &adapter;
}

#define READ_ONCE(v) (v)

static struct pca_tfcp_info *dev_get_drvdata(struct device *d)
{
	assert(d == &adapter.dev && d->refs == 1 && adapter.ops_lock);
	return &tfcp;
}

static void put_device(struct device *d)
{
	assert(d->refs == 1 && !adapter.ops_lock);
	d->refs--;
}
