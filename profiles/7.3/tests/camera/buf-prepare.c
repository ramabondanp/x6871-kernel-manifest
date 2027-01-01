// SPDX-License-Identifier: GPL-2.0-only
/* Host model of a vb2 plane for the real isp7_1 buffer prepare callback. */
#include <stdbool.h>
#include <stdio.h>

#define dev_info(dev, ...) ((void)(dev))
#define dev_dbg(dev, ...) ((void)(dev))
#define WARN_ON_ONCE(cond) ({ bool __c = (cond); warnings += __c; __c; })
#define V4L2_FIELD_NONE 1
#define VIDEO_MAX_PLANES 8
#define V4L2_TYPE_IS_OUTPUT(type) ((type) == OUTPUT || (type) == V4L2_BUF_TYPE_META_OUTPUT)
#define mtk_cam_vbq_to_vdev(q) ((q)->node)
#define to_vb2_v4l2_buffer(vb) ((struct vb2_v4l2_buffer *)(vb))

enum { CAPTURE, OUTPUT, V4L2_BUF_TYPE_META_OUTPUT, V4L2_BUF_TYPE_META_CAPTURE };

static int warnings;

struct v4l2_format {
	struct {
		struct { unsigned int buffersize; } meta;
		struct { struct { unsigned int sizeimage; } plane_fmt[VIDEO_MAX_PLANES]; } pix_mp;
	} fmt;
};

struct mtk_cam_video_device {
	struct { bool need_cache_sync_on_prepare; const char *name; } desc;
	struct v4l2_format active_fmt;
};

struct vb2_queue { int type; bool streaming; void *dev; struct mtk_cam_video_device *node; };
struct vb2_plane { void *mem_priv; unsigned int length; unsigned int bytesused; };
struct vb2_buffer {
	struct vb2_queue *vb2_queue;
	unsigned int num_planes;
	struct vb2_plane planes[VIDEO_MAX_PLANES];
};

struct vb2_v4l2_buffer { struct vb2_buffer vb2_buf; int field; };

static void mtk_cam_vb2_sync_for_device(void *priv) { (void)priv; }

#include "prepare.inc"

static int check(const char *name, int type, unsigned int length, unsigned int format,
		 unsigned int expected)
{
	struct mtk_cam_video_device node = { 0 };
	struct vb2_queue q = { .type = type, .streaming = true, .node = &node };
	struct vb2_v4l2_buffer buf = {
		.vb2_buf = { .vb2_queue = &q, .num_planes = 1, .planes = { { .length = length } } },
	};
	unsigned long used;
	int ret, ok;

	node.active_fmt.fmt.meta.buffersize = format;
	node.active_fmt.fmt.pix_mp.plane_fmt[0].sizeimage = format;
	warnings = 0;
	ret = mtk_cam_vb2_buf_prepare(&buf.vb2_buf);
	used = vb2_get_plane_payload(&buf.vb2_buf, 0);
	ok = !ret && !warnings && used == expected;
	printf("%s %s: isi %lu, peringatan %d\n", ok ? "LULUS" : "GAGAL", name, used, warnings);
	return !ok;
}

int main(void)
{
	int failed = 0;

	failed += check("gambar lebih kecil dari format", CAPTURE, 15122432, 24000000, 15122432);
	failed += check("gambar sama dengan format", CAPTURE, 24000000, 24000000, 24000000);
	failed += check("gambar lebih besar dari format", CAPTURE, 24000000, 15122432, 15122432);
	failed += check("meta lebih kecil dari format", V4L2_BUF_TYPE_META_CAPTURE, 4096, 8192, 4096);
	failed += check("masukan tidak diubah", OUTPUT, 4096, 8192, 0);
	return !!failed;
}
