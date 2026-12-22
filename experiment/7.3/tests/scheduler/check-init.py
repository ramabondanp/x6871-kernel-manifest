#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Jalankan jalur inisialisasi modul dengan pengganti API kernel di host."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def function(source, name):
    match = re.search(r"^(?:static )?(?:int|void) (?:__init )?" + name +
                      r"\([^;{}]*\)\n\{.*?^\}", source, re.M | re.S)
    if not match:
        raise ValueError(name)
    return match[0]


def generate(lab):
    common = lab / "common"
    drivers = lab / "kernel_device_modules-7.3/drivers/misc/mediatek/task_turbo"
    task = (drivers / "task_turbo.c").read_text()
    vip = (drivers / "vip_engine.c").read_text()
    if "module_exit(" in task + vip:
        raise ValueError("Modul pemilik RVH harus tetap aktif")
    batch = function((common / "kernel/tracepoint.c").read_text(),
                     "android_rvh_probe_register_batch")
    turbo = function(task, "init_task_turbo")
    engine = function(vip, "init_vip_engine")
    rvh = re.findall(r"TURBO_RVH\((\w+)\)", turbo)
    if len(set(rvh)) != 6:
        raise ValueError("Jumlah RVH Task Turbo berubah")
    declarations = []
    for i, name in enumerate(rvh):
        declarations.append(f"#define TP_{name} points[{i}]")
    for hook in set(re.findall(r"register_trace_android_vh_(\w+)\(", turbo + engine)):
        declarations += [
            f'#define register_trace_android_vh_{hook}(fn, data) get("{hook}:" #fn)',
            f'#define unregister_trace_android_vh_{hook}(fn, data) put("{hook}:" #fn)',
        ]
    for src, init, flag in ((task, turbo, "turbo_ready"), (vip, engine, "vip_ready")):
        callbacks = set(re.findall(r"register_trace_android_\w+\(\s*(\w+),", init))
        if src == task:
            callbacks.update("probe_android_rvh_" + name for name in rvh)
        else:
            callbacks.add("tt_input_event")
        for callback in callbacks:
            if f"smp_load_acquire(&{flag})" not in function(src, callback):
                raise ValueError(callback)
    for ptr, ref, value in re.findall(r"^\t(\w+) = (&?)(\w+);", engine + turbo, re.M):
        declarations.append(f"static int *{ptr}, {value}_value;")
        declarations.append(f"#define {value} " + ("" if ref else "&") + value + "_value")
    pointers = re.findall(r"^\t(\w+) = &?\w+;", engine + turbo, re.M)
    declarations.append("#define PUBLISHED (" + " || ".join(pointers) + ")")
    return "\n".join([*declarations, batch, function(vip, "free_cpu_time"),
                      function(vip, "init_cpu_time"), turbo, engine])


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "init.inc").write_text(generate(Path(sys.argv[1])))
        subprocess.run(["cc", "-std=gnu11", "-Wall", "-Werror", "-I", root,
                        Path(__file__).with_name("init.c"), "-o", root / "check"], check=True)
        for module, steps in (("task", 17), ("vip", 12)):
            for step in range(steps + 1):
                subprocess.run([root / "check", module, str(step)], check=True)
        for slot in range(6):
            subprocess.run([root / "check", "busy", str(slot)], check=True)
        subprocess.run([root / "check", "shared", "0"], check=True)
    print("PASS 29 kegagalan tahap, 6 RVH penuh, 2 sukses dan 1 RVH bersama")


if __name__ == "__main__":
    main()
