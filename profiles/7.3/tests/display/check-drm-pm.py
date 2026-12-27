#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji host penantian kernel_pm DRM v1 dengan batas 10 detik."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def extract(source, pattern, name):
    match = re.search(pattern, source, re.M | re.S)
    if not match:
        raise ValueError(name)
    return match[0]


def generate(lab):
    drm = lab / "kernel_device_modules-7.3/drivers/gpu/drm/mediatek/mediatek_v2/v1"
    header = (drm / "mtk_drm_drv.h").read_text()
    drv = (drm / "mtk_drm_drv.c").read_text()
    crtc = (drm / "mtk_drm_crtc.c").read_text()
    gem = (drm / "mtk_drm_gem.c").read_text()
    commit = extract(drv, r"^static int mtk_atomic_commit\(.*?^\}", "mtk_atomic_commit")
    wk_lock = extract(crtc, r"^static int mtk_drm_crtc_wk_lock\([^;{}]*\)\n\{.*?^\}",
                      "wk_lock")
    submit = extract(gem, r"^int mtk_drm_ioctl_mml_gem_submit\(.*?^\}",
                     "mtk_drm_ioctl_mml_gem_submit")
    for source, name in ((drv, "drv"), (crtc, "crtc"), (gem, "gem")):
        if re.search(r"wait_event_interruptible\([^;]*kernel_pm", source):
            raise ValueError(f"Penantian kernel_pm tanpa batas di {name}")
    if "mtk_drm_pm_wait_ready(&private->kernel_pm)" not in commit:
        raise ValueError("Commit tidak memakai penantian berbatas")
    abort = commit.index("drm_atomic_helper_unprepare_planes(drm, state)")
    if abort > commit.index("flush_work(&private->commit.work)"):
        raise ValueError("Abort commit harus sebelum flush_work")
    if commit.count("drm_atomic_helper_unprepare_planes(drm, state)") != 2:
        raise ValueError("Abort dan shutdown commit harus melepas prepared planes")
    if "return err;" not in commit:
        raise ValueError("Commit abort harus mengembalikan kesalahan")
    if "mtk_drm_pm_wait_ready(&priv->kernel_pm)" not in wk_lock:
        raise ValueError("Wakelock tidak memakai penantian berbatas")
    if "wk_lock_cnt" not in wk_lock:
        raise ValueError("Wakelock tidak melacak kepemilikan per CRTC")
    if wk_lock.count("atomic_inc(&mtk_crtc->wk_lock_cnt)") != 1 or \
            wk_lock.count("atomic_dec(&mtk_crtc->wk_lock_cnt)") != 2:
        raise ValueError("Pasangan wakelock per CRTC tidak seimbang")
    if "mtk_drm_pm_wait_resume(&priv->kernel_pm)" not in submit:
        raise ValueError("MML submit tidak memakai penantian resume")
    if submit.index("mtk_drm_pm_wait_resume(&priv->kernel_pm)") > submit.index("kzalloc("):
        raise ValueError("MML submit harus gagal sebelum alokasi")
    if "if (mtk_drm_crtc_wk_lock(crtc, 1" not in crtc:
        raise ValueError("Pemanggil get wakelock tidak memeriksa hasil")
    controls = {}
    for name in ("mtk_drm_setbacklight", "mtk_drm_switch_spr", "mtk_drm_setbacklight_grp",
                 "mtk_drm_crtc_set_panel_hbm", "mtk_crtc_user_cmd_impl", "mtk_drm_aod_setbacklight"):
        body = extract(crtc, rf"^int {name}\(.*?^\}}", name)
        controls[name] = body
        if body.index("cmdq_pkt_create(") > body.index("IS_ERR_OR_NULL(cmdq_handle)"):
            raise ValueError(f"{name} harus memeriksa hasil alokasi CMDQ")
    body = controls["mtk_drm_aod_setbacklight"]
    if not (body.index("goto power_down;") < body.index("ret = cmdq_pkt_flush(")
            < body.index("power_down:") < body.index("cmdq_mbox_disable(")
            < body.index("mtk_drm_top_clk_disable_unprepare(")):
        raise ValueError("Cleanup AOD tidak mencakup kegagalan CMDQ")
    if not (commit.index('"mml_wait"') < commit.index("wait_event_interruptible(mtk_crtc->signal_mml")
            < commit.index('"mml_wait_end"') < commit.index('"commit_lock"')):
        raise ValueError("Trace penantian MML tidak lengkap")
    return "\n".join([
        extract(header, r"^static inline int mtk_drm_pm_wait_ready\(.*?^\}", "wait_ready"),
        extract(header, r"^static inline int mtk_drm_pm_wait_resume\(.*?^\}", "wait_resume"),
    ])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-drm-pm.py LAB_FULL")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "drm_pm.inc").write_text(generate(Path(sys.argv[1])))
        subprocess.run([os.environ.get("HOSTCC", "cc"), "-std=gnu11", "-Wall", "-Werror",
                        "-I", root, Path(__file__).with_name("drm-pm.c"),
                        "-o", root / "check"], check=True)
        subprocess.run([root / "check"], check=True)
