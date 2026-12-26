// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <endian.h>
#include <linux/usb/ch9.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint8_t u8;
typedef uint32_t u32;
#define DEFINE_SPINLOCK(lock) pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER
#define spin_lock_irqsave(lock, flags) do { (flags) = 0; pthread_mutex_lock(lock); } while (0)
#define spin_unlock_irqrestore(lock, flags) do { (void)(flags); pthread_mutex_unlock(lock); } while (0)
#define READ_ONCE(x) __atomic_load_n(&(x), __ATOMIC_RELAXED)
#define IS_ENABLED(option) 1
#define IS_REACHABLE(option) 1
#define EXPORT_SYMBOL_GPL(name)
#define le16_to_cpu(x) le16toh(x)
#define dev_name(dev) (dev)
#define min(a, b) ((a) < (b) ? (a) : (b))
#define min_t(type, a, b) min((type)(a), (type)(b))
#define ALIGN(n, a) (((n) + (a) - 1) & ~((a) - 1))
#define __aligned(n) __attribute__((aligned(n)))
#define offsetofend(t, f) (offsetof(t, f) + sizeof(((t *)0)->f))
#define dev_dbg(...)
#define MU3D_EP0_STATE_TX_END 1
#define EP0_W1C_BITS 0
#define mtu3_readl(base, reg) 0
#define mtu3_writel(base, reg, val) ((void)(val))
#define EP0_TXPKTRDY 1
#define next_ep0_request(mtu) (&(mtu)->mreq)

struct usb_request {
	u8 *buf;
	u32 actual, length, zero;
};
struct mtu3_request {
	struct usb_request request;
};
struct mtu3_ep {
	u32 maxpacket, used;
	u8 data[1024];
};
struct mtu3 {
	const char *dev;
	struct mtu3_request mreq;
	struct mtu3_ep *ep0;
	struct { struct mtu3_ep *ep0; } g;
	bool pd_config_reply;
	int ep0_state;
};
struct tcpc {
	struct { struct { bool explicit_contract; } pe_data; } pd_port;
};
struct mt6375_tcpc_data {
	struct tcpc *tcpc;
	struct desc { const char *name; } *desc;
};

static bool mt6895 = true;

static bool of_machine_is_compatible(const char *name)
{
	return mt6895 && !strcmp(name, "mediatek,MT6895");
}

static void ep0_write_fifo(struct mtu3_ep *ep, const u8 *data, u32 len)
{
	assert(ep->used % 4 == 0 && ep->used + len <= sizeof(ep->data));
	memcpy(ep->data + ep->used, data, len);
	ep->used += len;
}

#include "mtu3-pd.inc"

static struct mtu3_ep ep;
static struct mtu3 mtu = { .dev = "11201000.usb0", .ep0 = &ep, .g.ep0 = &ep };
static struct usb_ctrlrequest setup = {
	.bRequestType = USB_DIR_IN,
	.bRequest = USB_REQ_GET_DESCRIPTOR,
};

static void transfer(u32 count, u32 maxp, u8 size, u8 type, bool change)
{
	struct usb_request *req = &mtu.mreq.request;
	u8 input[1024], before[1024], expected[1024];

	for (u32 i = 0; i < sizeof(input); i++)
		input[i] = i;
	input[0] = size;
	input[1] = type;
	input[7] = 0xa0;
	input[8] = 250;
	/* A second packet resembling a header must pass through unchanged. */
	memcpy(input + maxp, input, 9);
	memcpy(before, input, sizeof(input));
	memcpy(expected, input, sizeof(input));
	if (change) {
		expected[7] = 0xe0;
		expected[8] = 0;
	}
	ep.maxpacket = maxp;
	ep.used = 0;
	*req = (struct usb_request){ .buf = input, .length = count };
	mtu.pd_config_reply = mtu3_pd_config_reply(&mtu, &setup);
	do {
		ep0_tx_state(&mtu);
		mtu.pd_config_reply = false;
	} while (req->actual < count);
	assert(ep.used == count && req->actual == count);
	assert(!memcmp(ep.data, expected, count));
	assert(!memcmp(input, before, sizeof(input)));
}

static atomic_bool stop;
static atomic_uint reads;

static void *reader(void *unused)
{
	while (!atomic_load(&stop)) {
		mtu3_pd_config_reply(&mtu, &setup);
		atomic_fetch_add(&reads, 1);
	}
	return NULL;
}

int main(void)
{
	struct desc desc = { "type_c_port0" };
	struct tcpc tcpc = { 0 };
	struct mt6375_tcpc_data chip = { &tcpc, &desc };
	pthread_t thread;

	setup.wValue = htole16(USB_DT_CONFIG << 8);
	transfer(64, 64, 9, 2, false);
	mt6375_bind_usb_pd(&chip, true);
	transfer(64, 64, 9, 2, false);
	tcpc.pd_port.pe_data.explicit_contract = true;
	for (u32 n = 0; n <= 1024; n++) {
		transfer(n, 64, 9, 2, true);
		transfer(n, 512, 9, 2, true);
	}
	transfer(64, 64, 8, 2, false);
	transfer(64, 64, 9, 7, false);
	setup.bRequestType = USB_DIR_IN | USB_TYPE_VENDOR;
	transfer(64, 64, 9, 2, false);
	setup.bRequestType = USB_DIR_OUT;
	transfer(64, 64, 9, 2, false);
	setup.bRequestType = USB_DIR_IN;
	setup.bRequest = USB_REQ_GET_STATUS;
	transfer(64, 64, 9, 2, false);
	setup.bRequest = USB_REQ_GET_DESCRIPTOR;
	setup.wValue = htole16(USB_DT_OTHER_SPEED_CONFIG << 8);
	transfer(64, 64, 9, 2, false);
	setup.wValue = htole16(USB_DT_CONFIG << 8);
	mtu.dev = "11201000.usb1";
	transfer(64, 64, 9, 2, false);
	mtu.dev = "11201000.usb0";
	tcpc.pd_port.pe_data.explicit_contract = false;
	transfer(64, 64, 9, 2, false);
	tcpc.pd_port.pe_data.explicit_contract = true;
	transfer(64, 64, 9, 2, true);
	desc.name = NULL;
	mt6375_bind_usb_pd(&chip, false);
	transfer(64, 64, 9, 2, false);
	mt6375_bind_usb_pd(&chip, true);
	assert(!port0_contract);
	desc.name = "type_c_port1";
	mt6375_bind_usb_pd(&chip, true);
	assert(!port0_contract);
	desc.name = "type_c_port0";
	mt6895 = false;
	mt6375_bind_usb_pd(&chip, true);
	assert(!port0_contract);
	mt6895 = true;

	assert(!pthread_create(&thread, NULL, reader, NULL));
	while (!atomic_load(&reads))
		;
	for (int i = 0; i < 20000; i++) {
		struct mt6375_tcpc_data other = { calloc(1, sizeof(struct tcpc)), &desc };

		assert(other.tcpc);
		mt6375_bind_usb_pd(&chip, true);
		mt6375_bind_usb_pd(&other, true);
		mt6375_bind_usb_pd(&chip, false);
		assert(port0_contract == &other.tcpc->pd_port.pe_data.explicit_contract);
		mt6375_bind_usb_pd(&other, false);
		free(other.tcpc);
		assert(!port0_contract);
	}
	atomic_store(&stop, true);
	assert(!pthread_join(thread, NULL));
	puts("PASS MTU3 PD: 2050 transfer, kontrol negatif, 20000 siklus lepas");
	return 0;
}
