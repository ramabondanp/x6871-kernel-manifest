#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Simulasikan antrean CMDQ DRM v1 dan syarat pelepasan present fence."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def generate(lab):
    drm = lab / "kernel_device_modules-7.3/drivers/gpu/drm/mediatek/mediatek_v2/v1"
    crtc = (drm / "mtk_drm_crtc.c").read_text()
    debug = (drm / "mtk_debug.c").read_text()
    entry = (drm / "mtk_debug.h").read_text()
    for src, start, end in [
        (entry, "struct cb_data_store {", "\n};"),
        (crtc, "struct mtk_frame_cb {", "\n};"),
        (crtc, "static struct mtk_cmdq_cb_data *mtk_alloc_frame_cb(", "\n}"),
        (debug, "bool mtk_drm_add_cb_data(", "\n}"),
        (debug, "struct cb_data_store *mtk_drm_pop_cb_data(", "\n}"),
        (crtc, "static void ddp_cmdq_cb(", "\n}"),
    ]:
        pos = src.index(start)
        yield src[pos:src.index(end, pos) + len(end)]
    flush = crtc.split("static void mtk_drm_crtc_atomic_flush(", 1)[1].split("\n}", 1)[0]
    if "cb_data = mtk_alloc_frame_cb(index);" not in flush:
        raise ValueError("Alokasi callback berbeda")
    assign = re.search(r"^\tcb_data->pres_fence_idx = .*?;\n\tif \((.*?)\) \{", flush, re.M)
    worker = crtc.split("static void _ddp_cmdq_cb(", 1)[1].split("\n}", 1)[0]
    guards = re.findall(r"^\tif \((.*pres_fence_idx != U32_MAX)\) \{", worker, re.M)
    if not assign or len(guards) != 2 or worker.count("mtk_release_present_fence(") != 3:
        raise ValueError("Periksa jalur backup, VDO dan MSync")
    yield "static int stages(struct mtk_cmdq_cb_data *cb_data, struct state *mtk_crtc_state,"
    yield "                  int id, struct device *priv) {"
    yield assign[0].split("\n")[0]
    yield f"return ({assign[1]}) | (({guards[0]}) << 1) | (({guards[1]}) << 2); }}"
    for token in ("cmdq_pkt_wait_complete(", "cmdq_pkt_destroy(", "kfree(cb_data);"):
        worker = worker.split(token, 1)[1]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-fence.py LAB_FULL")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "fence.inc").write_text("\n".join(generate(Path(sys.argv[1]))) + "\n")
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-pthread", "-I", root, Path(__file__).with_name("fence.c"),
                        "-o", root / "check"], check=True)
        subprocess.run([root / "check"], timeout=30, check=True)
