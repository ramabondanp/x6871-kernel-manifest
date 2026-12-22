#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji teardown JPEG SP09.5 serta simulasi probe gagal, remove dan shutdown."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


FUNCTIONS = [
    "jpeg_get_node_index",
    "jpeg_drv_prepare_qos_request",
    "jpeg_drv_hybrid_dec_prepare_dvfs",
    "jpeg_drv_hybrid_dec_teardown",
    "jpeg_drv_unregister_pm_notifiers",
    "jpeg_drv_remove_proc",
    "jpeg_drv_release_resources",
    "jpeg_drv_release_node",
    "jpeg_drv_init_core",
    "jpeg_probe",
    "jpeg_remove",
    "jpeg_shutdown",
]


def extract_block(source, start):
    pos = source.index(start)
    depth = 0
    for index in range(pos, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[pos:index + 1]
    raise ValueError(f"Blok tidak lengkap: {start}")


def extract_function(source, name):
    pattern = re.compile(
        r"^(?:static\s+)?(?:void|unsigned int|int|bool|irqreturn_t)\s+" +
        r"(?:(?:__init|__exit)\s+)?" +
        re.escape(name) + r"\([^;{}]*\)\n\{", re.M)
    match = pattern.search(source)
    if not match:
        raise ValueError(f"Fungsi {name} tidak ditemukan")
    start = match.start()
    brace = source.index("{", start)
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise ValueError(f"Fungsi tidak lengkap: {name}")


def generate(source_dir):
    jpeg = source_dir / "drivers/misc/mediatek/jpeg"
    driver = (jpeg / "jpeg_drv.c").read_text()
    header = (jpeg / "jpeg_drv.h").read_text()

    defs = extract_block(header, "struct JpegDeviceStruct {") + ";"
    funcs = "\n\n".join(extract_function(driver, name) for name in FUNCTIONS)

    for token in (
            "jpeg_drv_hybrid_dec_teardown", "jpeg_drv_release_resources",
            "jpeg_drv_release_node", "jpeg_drv_init_core", "irq_dispose_mapping",
            "mtk_icc_put", "clk_put", "iounmap", "dev_pm_opp_of_remove_table",
            "device_link_del", "__pm_runtime_disable", "unregister_pm_notifier",
            "irq_requested", "jpeg_link", "dvfs_opp_added", "pm_runtime_enabled",
            "pm_suspend_notifier_registered", "pm_post_suspend_notifier_registered",
            "proc_created"):
        text = header if token in ("irq_requested", "jpeg_link",
                                   "dvfs_opp_added", "pm_runtime_enabled",
                                   "pm_suspend_notifier_registered",
                                   "pm_post_suspend_notifier_registered",
                                   "proc_created") else driver
        if token not in text:
            raise ValueError(f"Token wajib tidak ditemukan: {token}")

    for forbidden in ("regulator_put", "devm_clk_put"):
        if forbidden in driver:
            raise ValueError(f"Resource devm tidak boleh dilepas manual: {forbidden}")
    if "kfree(pdev->dev.dma_parms)" in driver:
        raise ValueError("dma_parms dikelola devm")

    remove = extract_function(driver, "jpeg_remove")
    shutdown = extract_function(driver, "jpeg_shutdown")
    probe = extract_function(driver, "jpeg_probe")
    release = extract_function(driver, "jpeg_drv_release_resources")
    if remove.index("jpeg_drv_hybrid_dec_teardown") > \
            remove.index("jpeg_drv_release_node"):
        raise ValueError("Teardown harus sebelum pelepasan resource")
    if remove.index("jpeg_drv_release_node") > remove.index("atomic_dec(&nodeCount)"):
        raise ValueError("nodeCount harus dikurangi setelah pelepasan resource")
    if "free_irq" in remove:
        raise ValueError("free_irq harus dilakukan helper resource")
    if "jpeg_drv_hybrid_dec_teardown" not in shutdown:
        raise ValueError("Shutdown harus memakai helper teardown")
    if "err_release:" not in probe or "goto err_release" not in probe:
        raise ValueError("Probe tidak memakai jalur pelepasan terpusat")
    if probe.index("err_release:") > probe.index("atomic_dec(&nodeCount)"):
        raise ValueError("Probe harus mengurangi nodeCount pada error path")
    if "irq_requested[i]" not in release:
        raise ValueError("free_irq harus memeriksa flag irq_requested")
    if "remove_proc_entry" in extract_function(driver, "jpeg_exit"):
        raise ValueError("Proc entry tidak boleh dilepas ganda di jpeg_exit")

    return defs, funcs


def main():
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-jpeg.py DEVICE_SRC")
    source_dir = Path(sys.argv[1])
    defs, funcs = generate(source_dir)
    tmp_base = Path(os.environ.get("TMPDIR", ""))
    if not str(tmp_base) or tmp_base == Path("/tmp"):
        tmp_base = Path.home() / "tmp"
    tmp_base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp_base) as tmp:
        root = Path(tmp)
        (root / "jpeg_defs.inc").write_text(defs + "\n")
        (root / "jpeg_funcs.inc").write_text(funcs + "\n")
        for cc in ("gcc", "clang"):
            binary = root / f"jpeg-sim-{cc}"
            flags = ["-std=gnu11", "-Wall", "-Werror", "-I", root]
            if cc == "gcc":
                flags.append("-Wno-memset-elt-size")
            subprocess.run([cc, *flags,
                            Path(__file__).with_name("jpeg-sim.c"),
                            "-o", binary], check=True)
            subprocess.run([binary], check=True)
    print("jpeg source checks passed")


if __name__ == "__main__":
    main()
