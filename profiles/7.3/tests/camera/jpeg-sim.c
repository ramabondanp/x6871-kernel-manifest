// SPDX-License-Identifier: GPL-2.0-only
/*
 * Host simulation for JPEG hybrid decoder probe, remove and shutdown paths.
 * The generated include supplies the patched driver functions from jpeg_drv.c.
 */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define HW_CORE_NUMBER 3
#define JPEG_LARB_COUNT 2
#define MAX_FREQ_STEP 10
#define MAX_FAKE 64
#define __iomem
#define GFP_KERNEL 0
#define IRQF_TRIGGER_HIGH 1
#define DL_FLAG_PM_RUNTIME 1
#define DL_FLAG_STATELESS 2
#define MMDVFS_VER_V5 5
#define VCP_PWR_USR_JPEGDEC 18
#define DMA_BIT_MASK(n) ((1ULL << (n)) - 1)

#define ERR_PTR(err) ((void *)(long)(err))
#define IS_ERR(ptr) ((unsigned long)(ptr) >= (unsigned long)-4095)
#define IS_ERR_OR_NULL(ptr) (!(ptr) || IS_ERR(ptr))
#define PTR_ERR(ptr) ((long)(ptr))

typedef uint32_t u32;
typedef int irqreturn_t;
typedef int wait_queue_head_t;
typedef int atomic_t;

struct device_node {
	const char *name;
};

struct dma_parms {
	int dummy;
};

struct device {
	struct device_node *of_node;
	struct dma_parms *dma_parms;
};

struct platform_device {
	struct device dev;
};

struct clk {
	int id;
};

struct regulator {
	int id;
};

struct icc_path {
	int id;
};

struct device_link {
	int id;
};

struct notifier_block {
	int (*notifier_call)(struct notifier_block *nb,
			     unsigned long action, void *data);
	int priority;
};

struct mutex {
	int dummy;
};

struct of_phandle_args {
	uint32_t args[4];
};

struct dev_pm_opp {
	int dummy;
};

struct proc_ops {
	int dummy;
};

struct proc_dir_entry {
	int dummy;
};

struct dmabuf_info {
	void *o_dbuf;
	void *o_attach;
	void *o_sgt;
	void *i_dbuf;
	void *i_attach;
	void *i_sgt;
};

enum JPEG_DEC_LARB_PORT {
	JPEG_DEC_WDMA,
	JPEG_DEC_BSDMA,
	JPEG_DEC_HUFF_OFFSET,
	JPEG_DEC_LARB_PORT_MAX,
};

#include "jpeg_defs.inc"

static struct JpegDeviceStruct gJpegqDev;
static atomic_t nodeCount;
static wait_queue_head_t hybrid_dec_wait_queue[HW_CORE_NUMBER];
static struct mutex jpeg_hybrid_dec_lock;
static bool dec_hwlocked[HW_CORE_NUMBER];
static bool dec_hw_enable[HW_CORE_NUMBER];
static unsigned int _jpeg_hybrid_dec_int_status[HW_CORE_NUMBER];
static struct dmabuf_info bufInfo[HW_CORE_NUMBER];
static const char *jpegdec_cg_name[] = {
	"MT_CG_VENC_JPGDEC",
	"MT_CG_VENC_JPGDEC_C1",
	"MT_CG_VENC_JPGDEC_C2",
};
static const char *jpegdec_wdma_name[] = {
	"path_jpegdec0_wdma",
	"path_jpegdec1_wdma",
	"path_jpegdec2_wdma",
};
static const char *jpegdec_bsdma_name[] = {
	"path_jpegdec0_bsdma",
	"path_jpegdec1_bsdma",
	"path_jpegdec2_bsdma",
};
static const char *jpegdec_huff_offset_name[] = {
	"path_jpegdec0_huff_offset",
	"path_jpegdec1_huff_offset",
	"path_jpegdec2_huff_offset",
};

#define JPEG_LOG(level, format, args...) do { } while (0)

static int fail_iomap_at = -1;
static int fail_irqmap_at = -1;
static int fail_request_irq_at = -1;
static int fail_clk_at = -1;
static int fail_opp_add;
static int fail_larbnode;
static int fail_larbdev;
static int fail_device_link;
static int fail_dma_mask;
static int fail_pm_notifier;
static int fail_proc_create;
static int sim_core_num;
static int sim_opt_maps;
static int sim_ccf_one_step;
static int sim_smmu_v3;
static int sim_icc_mode = 1;

static int map_allocated;
static int iounmap_calls;
static int map_next_id;
static uintptr_t fake_map_addr[MAX_FAKE];
static int fake_map_used[MAX_FAKE];

static struct clk fake_clks[MAX_FAKE];
static int fake_clk_used[MAX_FAKE];
static struct clk fake_devm_clk = { .id = -1 };
static int clk_get_calls;
static int clk_next_id;
static int clk_put_calls;
static int devm_clk_get_calls;
static int devm_regulator_calls;

static int irqmap_calls;
static int irqdispose_calls;
static int irq_next_id;
static int irq_mapped[MAX_FAKE];
static int irq_requested_tbl[MAX_FAKE];
static int irq_disabled_tbl[MAX_FAKE];
static int irq_req_calls;
static int irq_req_ok;
static int free_irq_calls;
static int disable_irq_calls;

static struct icc_path fake_iccs[MAX_FAKE];
static int fake_icc_used[MAX_FAKE];
static int icc_next_id;
static int icc_get_calls;
static int icc_put_calls;

static int opp_add_calls;
static int opp_add_ok;
static int opp_remove_calls;
static bool opp_active;

static struct device_link fake_link;
static int link_add_calls;
static int link_del_calls;
static bool link_active;

static int dma_mask_calls;
static struct dma_parms fake_dma_parms;

static int pm_enable_calls;
static int pm_disable_calls;

static int notifier_reg_calls;
static int notifier_unreg_calls;
static bool prep_active;
static bool post_active;

static struct proc_dir_entry fake_proc;
static int proc_create_calls;
static int proc_remove_calls;
static bool proc_active;

static int unlock_calls;
static int warn_count;

static struct device_node sensor_node = { .name = "jpgdec0" };
static struct device_node larb_node = { .name = "smi-larb" };
static struct platform_device probe_dev;
static struct platform_device larb_dev;
static struct device fake_smmu_dev;

static inline void atomic_inc(atomic_t *v)
{
	(*v)++;
}

static inline void atomic_dec(atomic_t *v)
{
	(*v)--;
}

static inline int atomic_read(const atomic_t *v)
{
	return *v;
}

static inline void atomic_set(atomic_t *v, int i)
{
	*v = i;
}

static int mutex_lock(struct mutex *lock)
{
	(void)lock;
	return 0;
}

static int mutex_unlock(struct mutex *lock)
{
	(void)lock;
	return 0;
}

static void usleep_range(unsigned long min, unsigned long max)
{
	(void)min;
	(void)max;
}

static void init_waitqueue_head(wait_queue_head_t *wq)
{
	(void)wq;
}

static void *of_iomap(struct device_node *np, int index)
{
	int id;

	(void)np;
	(void)index;
	if (fail_iomap_at >= 0 && map_allocated == fail_iomap_at)
		return NULL;
	id = map_next_id++;
	assert(id < MAX_FAKE);
	fake_map_addr[id] = 0x100000 + id * 0x1000;
	fake_map_used[id] = 1;
	map_allocated++;
	return (void *)fake_map_addr[id];
}

static void iounmap(void *addr)
{
	int i;

	for (i = 0; i < map_next_id; i++) {
		if (fake_map_addr[i] == (uintptr_t)addr) {
			assert(fake_map_used[i]);
			fake_map_used[i] = 0;
			iounmap_calls++;
			return;
		}
	}
	assert(0);
}

static struct clk *of_clk_get_by_name(struct device_node *np, const char *name)
{
	struct clk *clk;
	int id;

	(void)np;
	(void)name;
	if (fail_clk_at >= 0 && clk_get_calls == fail_clk_at)
		return ERR_PTR(-ENODEV);
	id = clk_next_id++;
	assert(id < MAX_FAKE);
	fake_clks[id].id = id;
	fake_clk_used[id] = 1;
	clk_get_calls++;
	clk = &fake_clks[id];
	return clk;
}

static void clk_put(struct clk *clk)
{
	int i;

	assert(clk != &fake_devm_clk);
	for (i = 0; i < clk_next_id; i++) {
		if (clk == &fake_clks[i]) {
			assert(fake_clk_used[i]);
			fake_clk_used[i] = 0;
			clk_put_calls++;
			return;
		}
	}
	assert(0);
}

static struct clk *devm_clk_get(struct device *dev, const char *name)
{
	(void)dev;
	(void)name;
	devm_clk_get_calls++;
	return &fake_devm_clk;
}

static struct regulator *devm_regulator_get_optional(struct device *dev,
						     const char *name)
{
	(void)dev;
	(void)name;
	devm_regulator_calls++;
	return ERR_PTR(-ENODEV);
}

static unsigned int irq_of_parse_and_map(struct device_node *np,
					 unsigned int index)
{
	unsigned int irq;

	(void)np;
	(void)index;
	if (fail_irqmap_at >= 0 && irqmap_calls == fail_irqmap_at)
		return 0;
	irq = 200 + irq_next_id++;
	assert(irq - 200 < MAX_FAKE);
	irq_mapped[irq - 200] = 1;
	irqmap_calls++;
	return irq;
}

static int jpeg_drv_hybrid_dec_isr(int irq, void *dev_id)
{
	(void)irq;
	(void)dev_id;
	return 1;
}

static int request_irq(unsigned int irq, int (*handler)(int, void *),
		       unsigned long flags, const char *name, void *dev_id)
{
	int idx = (int)irq - 200;

	(void)handler;
	(void)flags;
	(void)name;
	(void)dev_id;
	irq_req_calls++;
	assert(idx >= 0 && idx < MAX_FAKE);
	assert(irq_mapped[idx]);
	assert(!irq_requested_tbl[idx]);
	if (fail_request_irq_at >= 0 &&
	    irq_req_calls - 1 == fail_request_irq_at)
		return -EBUSY;
	irq_requested_tbl[idx] = 1;
	irq_req_ok++;
	return 0;
}

static void disable_irq(unsigned int irq)
{
	int idx = (int)irq - 200;

	assert(idx >= 0 && idx < MAX_FAKE);
	assert(irq_requested_tbl[idx]);
	irq_disabled_tbl[idx]++;
	disable_irq_calls++;
}

static void free_irq(unsigned int irq, void *dev_id)
{
	int idx = (int)irq - 200;

	(void)dev_id;
	assert(idx >= 0 && idx < MAX_FAKE);
	assert(irq_requested_tbl[idx]);
	assert(irq_mapped[idx]);
	irq_requested_tbl[idx] = 0;
	irq_disabled_tbl[idx] = 0;
	free_irq_calls++;
}

static void irq_dispose_mapping(unsigned int irq)
{
	int idx = (int)irq - 200;

	assert(idx >= 0 && idx < MAX_FAKE);
	assert(irq_mapped[idx]);
	assert(!irq_requested_tbl[idx]);
	irq_mapped[idx] = 0;
	irqdispose_calls++;
}

static void *mtk_smmu_get_shared_device(struct device *dev)
{
	(void)dev;
	return &fake_smmu_dev;
}

static struct icc_path *of_mtk_icc_get(struct device *dev, const char *name)
{
	int id;

	(void)dev;
	(void)name;
	if (sim_icc_mode == 0)
		return NULL;
	if (sim_icc_mode == 2)
		return ERR_PTR(-EINVAL);
	id = icc_next_id++;
	assert(id < MAX_FAKE);
	fake_iccs[id].id = id;
	fake_icc_used[id] = 1;
	icc_get_calls++;
	return &fake_iccs[id];
}

static void mtk_icc_put(struct icc_path *path)
{
	int i;

	assert(path && !IS_ERR(path));
	for (i = 0; i < icc_next_id; i++) {
		if (path == &fake_iccs[i]) {
			assert(fake_icc_used[i]);
			fake_icc_used[i] = 0;
			icc_put_calls++;
			return;
		}
	}
	assert(0);
}

static int dev_pm_opp_of_add_table(struct device *dev)
{
	(void)dev;
	opp_add_calls++;
	if (fail_opp_add)
		return -ENODEV;
	assert(!opp_active);
	opp_active = true;
	opp_add_ok++;
	return 0;
}

static int dev_pm_opp_of_remove_table(struct device *dev)
{
	(void)dev;
	assert(opp_active);
	opp_active = false;
	opp_remove_calls++;
	return 0;
}

static int dev_pm_opp_get_opp_count(struct device *dev)
{
	(void)dev;
	return 1;
}

static struct dev_pm_opp *dev_pm_opp_find_freq_ceil(struct device *dev,
						    unsigned long *freq)
{
	(void)dev;
	(void)freq;
	return ERR_PTR(-ENOENT);
}

static void dev_pm_opp_put(struct dev_pm_opp *opp)
{
	(void)opp;
}

static int mmdvfs_get_version(void)
{
	return 0;
}

static int of_property_read_u32(struct device_node *np, const char *propname,
				u32 *out)
{
	(void)np;
	if (!strcmp(propname, "core-num") && sim_core_num > 0) {
		*out = sim_core_num;
		return 0;
	}
	if (sim_opt_maps && !strcmp(propname, "jpeg-set-resource")) {
		*out = 7;
		return 0;
	}
	if (sim_opt_maps && !strcmp(propname, "jpeg-set-axdomain-base-idx")) {
		*out = 8;
		return 0;
	}
	return -EINVAL;
}

static int of_property_read_u32_index(struct device_node *np,
				      const char *propname, u32 index, u32 *out)
{
	(void)np;
	(void)propname;
	(void)index;
	(void)out;
	return -EINVAL;
}

static bool of_property_read_bool(struct device_node *np, const char *propname)
{
	(void)np;
	if (!strcmp(propname, "ccf-one-step"))
		return sim_ccf_one_step;
	return false;
}

static int of_property_match_string(struct device_node *np,
				    const char *propname, const char *string)
{
	(void)np;
	(void)propname;
	(void)string;
	return -1;
}

static int of_parse_phandle_with_args(struct device_node *np,
				      const char *list_name,
				      const char *cells_name, int index,
				      struct of_phandle_args *out_args)
{
	(void)np;
	(void)list_name;
	(void)cells_name;
	(void)index;
	(void)out_args;
	return -EINVAL;
}

static struct device_node *of_parse_phandle(struct device_node *np,
					    const char *phandle_name,
					    int index)
{
	(void)np;
	(void)phandle_name;
	(void)index;
	if (fail_larbnode)
		return NULL;
	return &larb_node;
}

static struct platform_device *of_find_device_by_node(struct device_node *np)
{
	(void)np;
	if (fail_larbdev)
		return NULL;
	return &larb_dev;
}

static void of_node_put(struct device_node *np)
{
	assert(np == &larb_node);
}

static struct device_link *device_link_add(struct device *consumer,
					   struct device *supplier,
					   unsigned int flags)
{
	(void)consumer;
	(void)supplier;
	(void)flags;
	if (fail_device_link)
		return NULL;
	assert(!link_active);
	link_active = true;
	link_add_calls++;
	return &fake_link;
}

static void device_link_del(struct device_link *link)
{
	assert(link == &fake_link);
	assert(link_active);
	link_active = false;
	link_del_calls++;
}

static bool smmu_v3_enabled(void)
{
	return sim_smmu_v3;
}

static int dma_set_mask_and_coherent(struct device *dev, unsigned long long mask)
{
	(void)dev;
	(void)mask;
	dma_mask_calls++;
	return fail_dma_mask ? -EIO : 0;
}

static void *devm_kzalloc(struct device *dev, unsigned long size, int flags)
{
	(void)dev;
	(void)size;
	(void)flags;
	return &fake_dma_parms;
}

static int dma_set_max_seg_size(struct device *dev, unsigned int size)
{
	(void)dev;
	(void)size;
	return 0;
}

static void pm_runtime_enable(struct device *dev)
{
	(void)dev;
	pm_enable_calls++;
}

static void __pm_runtime_disable(struct device *dev, bool rpm)
{
	(void)dev;
	(void)rpm;
	pm_disable_calls++;
}

static int jpeg_drv_hybrid_dec_suspend_prepare_notifier(
				struct notifier_block *nb,
				unsigned long action, void *data)
{
	(void)nb;
	(void)action;
	(void)data;
	return 0;
}

static int jpeg_drv_hybrid_dec_post_suspend_notifier(
				struct notifier_block *nb,
				unsigned long action, void *data)
{
	(void)nb;
	(void)action;
	(void)data;
	return 0;
}

static int register_pm_notifier(struct notifier_block *nb)
{
	if (fail_pm_notifier == 1 &&
	    nb == &gJpegqDev.pm_suspend_prepare_notifier)
		return -ENODEV;
	if (fail_pm_notifier == 2 &&
	    nb == &gJpegqDev.pm_post_suspend_notifier)
		return -ENODEV;
	if (nb == &gJpegqDev.pm_suspend_prepare_notifier) {
		assert(!prep_active);
		prep_active = true;
	} else if (nb == &gJpegqDev.pm_post_suspend_notifier) {
		assert(!post_active);
		post_active = true;
	} else {
		assert(0);
	}
	notifier_reg_calls++;
	return 0;
}

static int unregister_pm_notifier(struct notifier_block *nb)
{
	if (nb == &gJpegqDev.pm_suspend_prepare_notifier) {
		assert(prep_active);
		prep_active = false;
	} else if (nb == &gJpegqDev.pm_post_suspend_notifier) {
		assert(post_active);
		post_active = false;
	} else {
		assert(0);
	}
	notifier_unreg_calls++;
	return 0;
}

static struct proc_dir_entry *proc_create(const char *name, int mode,
					  struct proc_dir_entry *parent,
					  const struct proc_ops *ops)
{
	(void)name;
	(void)mode;
	(void)parent;
	(void)ops;
	if (fail_proc_create)
		return NULL;
	assert(!proc_active);
	proc_active = true;
	proc_create_calls++;
	return &fake_proc;
}

static void remove_proc_entry(const char *name, struct proc_dir_entry *parent)
{
	(void)name;
	(void)parent;
	assert(proc_active);
	proc_active = false;
	proc_remove_calls++;
}

static const struct proc_ops jpeg_fops = { 0 };

static void _jpeg_drv_hybrid_dec_unlock(unsigned int hwid)
{
	unlock_calls++;
	if (hwid < HW_CORE_NUMBER)
		dec_hwlocked[hwid] = false;
}

#define WARN_ON(cond) ({ bool __warn = !!(cond); \
	if (__warn) \
		warn_count++; \
	__warn; })

#include "jpeg_funcs.inc"

static void reset_sim(void)
{
	memset(&gJpegqDev, 0, sizeof(gJpegqDev));
	atomic_set(&nodeCount, 0);
	memset(hybrid_dec_wait_queue, 0, sizeof(hybrid_dec_wait_queue));
	memset(dec_hwlocked, 0, sizeof(dec_hwlocked));
	memset(dec_hw_enable, 0, sizeof(dec_hw_enable));
	memset(_jpeg_hybrid_dec_int_status, 0,
	       sizeof(_jpeg_hybrid_dec_int_status));
	memset(bufInfo, 0, sizeof(bufInfo));

	fail_iomap_at = -1;
	fail_irqmap_at = -1;
	fail_request_irq_at = -1;
	fail_clk_at = -1;
	fail_opp_add = 0;
	fail_larbnode = 0;
	fail_larbdev = 0;
	fail_device_link = 0;
	fail_dma_mask = 0;
	fail_pm_notifier = 0;
	fail_proc_create = 0;
	sim_core_num = 0;
	sim_opt_maps = 0;
	sim_ccf_one_step = 0;
	sim_smmu_v3 = 0;
	sim_icc_mode = 1;

	map_allocated = 0;
	iounmap_calls = 0;
	map_next_id = 0;
	memset(fake_map_addr, 0, sizeof(fake_map_addr));
	memset(fake_map_used, 0, sizeof(fake_map_used));

	memset(fake_clks, 0, sizeof(fake_clks));
	memset(fake_clk_used, 0, sizeof(fake_clk_used));
	clk_get_calls = 0;
	clk_next_id = 0;
	clk_put_calls = 0;
	devm_clk_get_calls = 0;
	devm_regulator_calls = 0;

	irqmap_calls = 0;
	irqdispose_calls = 0;
	irq_next_id = 0;
	memset(irq_mapped, 0, sizeof(irq_mapped));
	memset(irq_requested_tbl, 0, sizeof(irq_requested_tbl));
	memset(irq_disabled_tbl, 0, sizeof(irq_disabled_tbl));
	irq_req_calls = 0;
	irq_req_ok = 0;
	free_irq_calls = 0;
	disable_irq_calls = 0;

	memset(fake_iccs, 0, sizeof(fake_iccs));
	memset(fake_icc_used, 0, sizeof(fake_icc_used));
	icc_next_id = 0;
	icc_get_calls = 0;
	icc_put_calls = 0;

	opp_add_calls = 0;
	opp_add_ok = 0;
	opp_remove_calls = 0;
	opp_active = false;

	link_add_calls = 0;
	link_del_calls = 0;
	link_active = false;
	memset(&fake_link, 0, sizeof(fake_link));

	dma_mask_calls = 0;
	memset(&fake_dma_parms, 0, sizeof(fake_dma_parms));

	pm_enable_calls = 0;
	pm_disable_calls = 0;
	notifier_reg_calls = 0;
	notifier_unreg_calls = 0;
	prep_active = false;
	post_active = false;

	proc_create_calls = 0;
	proc_remove_calls = 0;
	proc_active = false;

	unlock_calls = 0;
	warn_count = 0;

	sensor_node.name = "jpgdec0";
	larb_node.name = "smi-larb";
	memset(&probe_dev, 0, sizeof(probe_dev));
	memset(&larb_dev, 0, sizeof(larb_dev));
	memset(&fake_smmu_dev, 0, sizeof(fake_smmu_dev));
	probe_dev.dev.of_node = &sensor_node;
}

static void assert_clean(void)
{
	int i;

	assert(atomic_read(&nodeCount) == 0);
	for (i = 0; i < HW_CORE_NUMBER; i++) {
		assert(!gJpegqDev.irq_requested[i]);
		assert(!gJpegqDev.hybriddecIrqId[i]);
		assert(!gJpegqDev.jpegClk[i]);
		assert(!gJpegqDev.hybriddecRegBaseVA[i]);
		assert(!gJpegqDev.jpeg_path_wdma[i]);
		assert(!gJpegqDev.jpeg_path_bsdma[i]);
		assert(!gJpegqDev.jpeg_path_huff_offset[i]);
	}
	assert(!gJpegqDev.ven0BaseVA);
	assert(!gJpegqDev.smiLarbBaseVA[0]);
	assert(!gJpegqDev.smiLarbBaseVA[1]);
	assert(!gJpegqDev.jpeg_link[0]);
	assert(!gJpegqDev.jpeg_link[1]);
	assert(!gJpegqDev.dvfs_opp_added);
	assert(!gJpegqDev.proc_created);
	assert(!gJpegqDev.pm_suspend_notifier_registered);
	assert(!gJpegqDev.pm_post_suspend_notifier_registered);
	assert(!gJpegqDev.pm_runtime_enabled[0]);
	assert(!gJpegqDev.pm_runtime_enabled[1]);
	for (i = 0; i < map_next_id; i++)
		assert(!fake_map_used[i]);
	for (i = 0; i < clk_next_id; i++)
		assert(!fake_clk_used[i]);
	for (i = 0; i < irq_next_id; i++) {
		assert(!irq_mapped[i]);
		assert(!irq_requested_tbl[i]);
	}
	for (i = 0; i < icc_next_id; i++)
		assert(!fake_icc_used[i]);
	assert(!opp_active);
	assert(!link_active);
	assert(!proc_active);
	assert(!prep_active);
	assert(!post_active);
	assert(map_allocated == iounmap_calls);
	assert(clk_get_calls == clk_put_calls);
	assert(irqmap_calls == irqdispose_calls);
	assert(irq_req_ok == free_irq_calls);
	assert(irq_req_ok == disable_irq_calls);
	assert(icc_get_calls == icc_put_calls);
	assert(opp_add_ok == opp_remove_calls);
	assert(link_add_calls == link_del_calls);
	assert(pm_enable_calls == pm_disable_calls);
	assert(notifier_reg_calls == notifier_unreg_calls);
	assert(proc_create_calls == proc_remove_calls);
}

static void test_success_remove(int opt_maps, int icc_mode, int ccf)
{
	int before;

	reset_sim();
	sim_opt_maps = opt_maps;
	sim_icc_mode = icc_mode;
	sim_ccf_one_step = ccf;
	assert(jpeg_probe(&probe_dev) == 0);
	assert(atomic_read(&nodeCount) == 1);
	assert(gJpegqDev.first_larb_core_num == 2);
	assert(dec_hw_enable[0]);
	assert(dec_hw_enable[1]);
	assert(notifier_reg_calls == 2);
	assert(proc_create_calls == 1);
	assert(opp_add_calls == 1 && opp_add_ok == 1);
	/* Without the vcore regulator the driver falls back to the clock. */
	assert(devm_regulator_calls == 1 && devm_clk_get_calls == 1);
	if (ccf) {
		assert(!pm_enable_calls);
		assert(!link_add_calls);
	} else {
		assert(pm_enable_calls == 1);
		assert(link_add_calls == 1);
	}
	assert(map_allocated == (opt_maps ? 4 : 2));
	if (icc_mode == 1)
		assert(icc_get_calls == 6);
	else
		assert(!icc_get_calls);

	/* Active decode on the second core is force-unlocked by teardown. */
	dec_hwlocked[1] = true;
	dec_hw_enable[1] = true;
	jpeg_shutdown(&probe_dev);
	assert(unlock_calls == 1);
	assert(!dec_hw_enable[0]);
	assert(!dec_hw_enable[1]);

	jpeg_remove(&probe_dev);
	assert_clean();

	before = free_irq_calls + iounmap_calls + clk_put_calls + icc_put_calls +
		 notifier_unreg_calls + proc_remove_calls + pm_disable_calls +
		 link_del_calls + opp_remove_calls + unlock_calls;
	jpeg_remove(&probe_dev);
	jpeg_shutdown(&probe_dev);
	assert(atomic_read(&nodeCount) == 0);
	assert(before == free_irq_calls + iounmap_calls + clk_put_calls +
			 icc_put_calls + notifier_unreg_calls +
			 proc_remove_calls + pm_disable_calls + link_del_calls +
			 opp_remove_calls + unlock_calls);
	assert_clean();
}

static void test_probe_fail(const char *name)
{
	int ret;

	(void)name;
	ret = jpeg_probe(&probe_dev);
	assert(ret < 0);
	assert_clean();
	/* Driver core does not call remove after a failed probe. */
	jpeg_remove(&probe_dev);
	assert_clean();
}

int main(void)
{
	int i;

	test_success_remove(0, 1, 0);
	test_success_remove(1, 1, 0);
	test_success_remove(0, 0, 0);
	test_success_remove(0, 2, 0);
	test_success_remove(0, 1, 1);

	for (i = 0; i < 2; i++) {
		reset_sim();
		fail_iomap_at = i;
		test_probe_fail("iomap");

		reset_sim();
		fail_irqmap_at = i;
		test_probe_fail("irqmap");

		reset_sim();
		fail_request_irq_at = i;
		test_probe_fail("request_irq");

		reset_sim();
		fail_clk_at = i;
		test_probe_fail("clk");
	}

	reset_sim();
	fail_larbdev = 1;
	test_probe_fail("larbdev");
	assert(warn_count >= 1);

	reset_sim();
	fail_device_link = 1;
	test_probe_fail("device_link");

	reset_sim();
	fail_dma_mask = 1;
	test_probe_fail("dma_mask");

	reset_sim();
	fail_pm_notifier = 1;
	test_probe_fail("pm_notifier_prepare");

	reset_sim();
	fail_pm_notifier = 2;
	test_probe_fail("pm_notifier_post");

	reset_sim();
	fail_proc_create = 1;
	test_probe_fail("proc_create");

	/* Optional paths must leave a probe that can still be removed cleanly. */
	reset_sim();
	fail_larbnode = 1;
	assert(jpeg_probe(&probe_dev) == 0);
	assert(!link_add_calls);
	jpeg_remove(&probe_dev);
	assert_clean();

	reset_sim();
	fail_opp_add = 1;
	assert(jpeg_probe(&probe_dev) == 0);
	assert(opp_add_calls == 1 && !opp_add_ok);
	assert(!devm_regulator_calls && !devm_clk_get_calls);
	assert(!gJpegqDev.dvfs_opp_added);
	jpeg_remove(&probe_dev);
	assert_clean();

	reset_sim();
	sim_smmu_v3 = 1;
	fail_dma_mask = 1;
	assert(jpeg_probe(&probe_dev) == 0);
	assert(!dma_mask_calls);
	jpeg_remove(&probe_dev);
	assert_clean();

	/* Remove while a core is still locked must tear down before cleanup. */
	reset_sim();
	assert(jpeg_probe(&probe_dev) == 0);
	dec_hwlocked[0] = true;
	dec_hw_enable[0] = true;
	jpeg_remove(&probe_dev);
	assert(unlock_calls == 1);
	assert_clean();

	printf("jpeg simulation passed\n");
	return 0;
}
