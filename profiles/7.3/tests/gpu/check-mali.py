#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Jalankan fungsi asli driver Mali a16w pada model host dengan ASan."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent
TREE = "gpu/gpu_mali/mali_avalon/a16w/drivers/gpu/arm/midgard"
CASES = {
    "clear-faults": "region tanpa antrean tidak ditulis",
    "fence-rcu": "fence dan metadata hidup selama pembaca RCU",
    "fence-meta": "metadata bertahan sampai fence terakhir",
    "umm-ok": "impor berhasil lalu dilepas sekali",
    "umm-map": "pemetaan gagal melepas dma-buf sekali",
    "umm-flags": "flag gagal melepas dma-buf sekali",
    "umm-alloc": "alokasi gagal melepas dma-buf sekali",
    "wait-state": "alasan blokir menentukan status tunggu",
    "pool-sync": "halaman kotor disinkronkan sebelum ditunda",
    "fence-fd": "fd dikembalikan saat salinan gagal",
    "tock": "maksimal empat aksi per penguncian",
}


def function(source, name, optional=False):
    match = re.search(rf"^(?:[\w]+[ *]+)+{name}\([^;{{}}]*\)\n{{\n.*?^}}\n", source, re.M | re.S)
    if not match and not optional:
        raise ValueError(f"Fungsi {name} tidak ditemukan")
    return match[0] if match else ""


def extract(tree):
    def read(name):
        return (tree / name).read_text()

    sched = read("csf/mali_kbase_csf_scheduler.c")
    limit = re.search(r"^#define CSF_SCHEDULER_MAX_TOCK_ACTIONS_PER_LOCK.*\n", sched, re.M)
    free = function(read("mali_kbase_mem.c"), "kbase_mem_kref_free")
    umm = re.search(r"^\tcase KBASE_MEM_TYPE_IMPORTED_UMM:\n.*?^\t\tbreak;\n", free, re.M | re.S)
    if not umm:
        raise ValueError("Pelepasan UMM tidak ditemukan")
    ops = read("mali_kbase_fence_ops.c")
    pool = read("mali_kbase_mem_pool.c")
    return "\n".join((
        limit[0] if limit else "",
        function(read("csf/mali_kbase_csf.c"), "kbase_csf_queue_group_clear_faults"),
        function(read("mali_kbase_fence.h"), "kbase_kcpu_dma_fence_meta_put"),
        function(ops, "kbase_fence_get_timeline_name"),
        function(ops, "kbase_fence_free_rcu", optional=True),
        function(ops, "kbase_fence_release"),
        "static void kref_free_umm(struct kbase_mem_phy_alloc *alloc)\n{\n\tswitch (alloc->type) {\n"
        + umm[0] + "\tdefault:\n\t\tabort();\n\t}\n\tfree(alloc);\n}\n",
        function(read("mali_kbase_mem_linux.c"), "kbase_mem_from_umm"),
        function(sched, "save_cs_wait_state"),
        function(pool, "kbase_mem_pool_free"),
        function(pool, "kbase_mem_pool_free_locked"),
        function(read("csf/mali_kbase_csf_kcpu.c"), "kbase_kcpu_fence_signal_prepare"),
        function(sched, "schedule_on_tock"),
    ))


def main():
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-mali.py VENDOR_SRC")
    code = extract(Path(sys.argv[1]) / TREE)
    failed = []
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        (tmp / "mali_funcs.inc").write_text(code)
        subprocess.run(["gcc", "-std=gnu11", "-g", "-Wall", "-Wno-unused", "-Werror",
                        "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                        "-I", tmp, HERE / "mali.c", "-o", tmp / "mali"], check=True)
        for case, title in CASES.items():
            run = subprocess.run([tmp / "mali", case], capture_output=True, text=True)
            lines = [x for x in run.stderr.splitlines()
                     if x.startswith("GAGAL") or "SUMMARY" in x or "runtime error" in x]
            detail = "" if run.returncode == 0 else " · " + (lines[0] if lines else run.stderr[-200:])
            detail = detail.replace(f"{tmp}/", "")
            print(f"{'OK' if run.returncode == 0 else 'GAGAL':5} {case:12} {title}{detail}")
            if run.returncode:
                failed.append(case)
    if failed:
        sys.exit("GAGAL: " + ", ".join(failed))
    print("OK: driver Mali")


if __name__ == "__main__":
    main()
