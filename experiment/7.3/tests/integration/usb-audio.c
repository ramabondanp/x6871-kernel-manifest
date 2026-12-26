// SPDX-License-Identifier: GPL-2.0-only
/* Model one PCM stream per chip. Execute the driver's format and UAC helpers. */
#include <assert.h>
#include <limits.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <linux/usb/ch9.h>

typedef uint8_t u8;
typedef int64_t ktime_t;
#define snd_pcm_format_t int

#define UAC_SET_CUR 1
#define __force
#define SNDRV_CARDS 2
#define SNDRV_PCM_STREAM_PLAYBACK 0
#define SNDRV_PCM_STREAM_CAPTURE 1
#define USB_ID(v, p) (((unsigned int)(v) << 16) | (p))
#define le16_to_cpu(x) (x)
#define READ_ONCE(x) (x)
#define dev_info(...) ((void)0)
#define lockdep_assert_held(lock) assert(*(lock))
#define spin_lock_irqsave(lock, flags) do { (flags) = 0; take(lock); } while (0)
#define spin_unlock_irqrestore(lock, flags) do { assert(!(flags)); drop(lock); } while (0)
#define interface_to_usbdev(intf) ((intf)->dev)
#define ktime_get() now
#define ktime_ms_delta(a, b) (((a) - (b)) / 1000000)
#define __ffs64(x) __builtin_ctzll(x)
#define snd_pcm_format_width(x) (x)
#define snd_pcm_rate_to_rate_bit(x) (1U << ((x) / 8000))
#define list_for_each_entry(item, head, member) for ((item) = *(head); (item); (item) = NULL)
#define list_for_each_entry_safe(item, next, head, member) \
	for ((item) = *(head), (next) = NULL; (item); (item) = (next))
#define list_del(node) ((void)0)
#define kmalloc_array(n, size, flags) (fail_alloc ? NULL : calloc(n, size))
#define kfree(x) free(x)
#define min(a, b) ((a) < (b) ? (a) : (b))
#define max(a, b) ((a) > (b) ? (a) : (b))

struct usb_host_endpoint { struct usb_endpoint_descriptor desc; };
struct usb_host_interface {
	struct usb_interface_descriptor desc;
	struct usb_host_endpoint *endpoint;
};
struct usb_interface_cache {
	int num_altsetting;
	struct usb_host_interface altsetting[2];
};
struct usb_host_config {
	struct usb_config_descriptor desc;
	struct usb_interface_cache *intf_cache[2];
};
struct usb_device {
	struct usb_device_descriptor descriptor;
	struct usb_host_config *actconfig;
	int state;
};
struct usb_interface { struct usb_device *dev; };
struct urb {
	struct usb_device *dev;
	void *setup_packet;
};
struct audioformat {
	unsigned int nr_rates, *rate_table, rates, rate_min, rate_max, formats;
	void *chmap;
};
struct snd_usb_substream {
	unsigned int num_formats, formats;
	struct audioformat *fmt_list;
};
struct snd_usb_stream { struct snd_usb_substream substream[2]; };
struct snd_usb_audio {
	struct usb_device *dev;
	struct snd_usb_stream *pcm_list;
	unsigned int usb_id;
	int index;
};

static bool uac_lock, fail_alloc;

static void take(bool *lock)
{
	assert(!*lock);
	*lock = true;
}

static void drop(bool *lock)
{
	assert(*lock);
	*lock = false;
}

static ktime_t now;
static struct usb_interface *uac_intf[SNDRV_CARDS];
static int resets;

static void usb_queue_reset_device(struct usb_interface *intf)
{
	assert(uac_lock && intf == uac_intf[0]);
	resets++;
}

#include "audio.inc"

static void formats(unsigned int usb_id, unsigned int in_count, unsigned int out_count)
{
	struct usb_device dev = { .descriptor.bcdDevice = 0x49 };
	struct snd_usb_stream stream = { 0 };
	struct snd_usb_audio chip = { .dev = &dev, .pcm_list = &stream, .usb_id = usb_id };
	struct audioformat fmt[2] = { 0 };

	for (int i = 0; i < 2; i++) {
		stream.substream[i].num_formats = 1;
		stream.substream[i].fmt_list = &fmt[i];
		fmt[i].formats = 1U << 16;
		fmt[i].nr_rates = 3;
		fmt[i].rate_table = calloc(3, sizeof(unsigned int));
		assert(fmt[i].rate_table);
		fmt[i].rate_min = fmt[i].rate_table[0] = 44100;
		fmt[i].rate_table[1] = 48000;
		fmt[i].rate_max = fmt[i].rate_table[2] = 96000;
	}
	xhci_mtk_usb_format_quirk(&chip);
	assert(fmt[0].nr_rates == out_count && fmt[1].nr_rates == in_count);
	if (usb_id == USB_ID(0x2a70, 0x1881) && !fail_alloc)
		assert(fmt[1].rate_min == 48000 && fmt[1].rate_table[0] == 48000);
	for (int i = 0; i < 2; i++) {
		assert(fmt[i].rate_max == fmt[i].rate_table[fmt[i].nr_rates - 1]);
		free(fmt[i].rate_table);
	}
}

static void recovery(void)
{
	struct usb_host_endpoint ep = { .desc.bEndpointAddress = 0x81 };
	struct usb_interface_cache audio = { .num_altsetting = 2 };
	struct usb_interface_cache video = { .num_altsetting = 1 };
	struct usb_host_config cfg = { .desc.bNumInterfaces = 2, .intf_cache = { &audio, &video } };
	struct usb_device dev = { .actconfig = &cfg, .state = USB_STATE_CONFIGURED };
	struct usb_ctrlrequest setup = { .wValue = 1, .bRequest = USB_REQ_SET_INTERFACE,
					 .bRequestType = USB_RECIP_INTERFACE };
	struct urb urb = { .dev = &dev, .setup_packet = &setup };
	struct usb_interface intf = { .dev = &dev };
	struct snd_usb_audio chip = { .index = 0 };
	const ktime_t start = 123456;

	audio.altsetting[0].desc.bInterfaceClass = USB_CLASS_AUDIO;
	audio.altsetting[1].desc.bInterfaceClass = USB_CLASS_AUDIO;
	audio.altsetting[1].desc.bNumEndpoints = 1;
	audio.altsetting[1].endpoint = &ep;
	video.altsetting[0].desc.bInterfaceClass = USB_CLASS_VIDEO;
	video.altsetting[0].desc.bInterfaceNumber = 1;
	assert(xhci_mtk_uac_track(&urb));
	setup.wIndex = 1;
	assert(!xhci_mtk_uac_track(&urb));
	setup.bRequestType = USB_TYPE_CLASS | USB_RECIP_INTERFACE;
	setup.bRequest = UAC_SET_CUR;
	assert(!xhci_mtk_uac_track(&urb));
	setup.wIndex = 0x300;
	assert(xhci_mtk_uac_track(&urb));
	setup.bRequestType = USB_TYPE_CLASS | USB_RECIP_ENDPOINT;
	setup.wIndex = 0x82;
	assert(!xhci_mtk_uac_track(&urb));
	setup.wIndex = 0x81;
	assert(xhci_mtk_uac_track(&urb));
	setup.wValue = 0;
	assert(!xhci_mtk_uac_track(&urb));
	assert(uac_ctrl_timeout_ms == 3000);
	uac_intf[0] = &intf;
	now = start + 3000999999LL;
	xhci_mtk_uac_dequeue(&urb, start);
	assert(!resets);
	now++;
	xhci_mtk_uac_dequeue(&urb, start);
	assert(resets == 1);
	dev.state = USB_STATE_NOTATTACHED;
	xhci_mtk_uac_dequeue(&urb, start);
	dev.state = USB_STATE_CONFIGURED;
	uac_ctrl_timeout_ms = 0;
	xhci_mtk_uac_dequeue(&urb, start);
	uac_ctrl_timeout_ms = 3000;
	xhci_mtk_deinit_snd_quirk(&chip);
	xhci_mtk_uac_dequeue(&urb, start);
	assert(resets == 1 && !uac_lock);
}

int main(void)
{
	formats(0, 3, 3);
	formats(USB_ID(0x2a70, 0x1881), 2, 3);
	formats(USB_ID(0x12d1, 0x3a07), 2, 2);
	fail_alloc = true;
	formats(USB_ID(0x2a70, 0x1881), 3, 3);
	fail_alloc = false;
	uac_out_min_rate = 48000;
	uac_in_min_rate = 192000;
	formats(0, 3, 2);
	uac_in_min_rate = 48000;
	uac_in_max_rate = 48000;
	formats(0, 1, 2);
	recovery();
	puts("PASS USB audio: rates, recovery, disconnect and composite recipients");
	return 0;
}
