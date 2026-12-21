#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Budget a local build using affinity, CPU quota and physical memory limits."""

import os
from pathlib import Path
import re
import sys


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def cgroups(proc, root):
    # Walk ancestors too. A leaf with "max" may still have a limited parent.
    for row in read(proc / "self/cgroup").splitlines():
        _, controllers, relative = row.split(":", 2)
        names = controllers.split(",")
        if not controllers:
            bases = [root]
        else:
            bases = [root / name for name in (controllers, "cpu", "cpu,cpuacct",
                                               "cpuacct,cpu", "memory")
                     if set(name.split(",")) & set(names) & {"cpu", "memory"}]
        for base in bases:
            yield base
            path = base
            for part in Path(relative).parts:
                if part in ("/", ".."):
                    continue
                path /= part
                yield path


def capacity(proc=Path("/proc"), root=Path("/sys/fs/cgroup")):
    cpus = len(os.sched_getaffinity(0))
    total = re.search(r"^MemTotal:\s+(\d+)", read(proc / "meminfo"), re.M)
    memory = int(total[1]) * 1024 if total else 4 * 1024**3
    for path in set(cgroups(proc, root)):
        pair = read(path / "cpu.max").split()
        if not pair:
            pair = [read(path / "cpu.cfs_quota_us"), read(path / "cpu.cfs_period_us")]
        if len(pair) == 2 and all(s.isdecimal() and int(s) > 0 for s in pair):
            cpus = min(cpus, max(1, int(pair[0]) // int(pair[1])))
        limit = read(path / "memory.max") or read(path / "memory.limit_in_bytes")
        if limit.isdecimal():
            memory = min(memory, int(limit))
    return cpus, memory // (1024**2)


def budget(cpus, mib, mode, env):
    def option(key, default):
        raw = env.get(key) or str(default)
        if not re.fullmatch("[1-9][0-9]*", raw):
            raise ValueError(f"{key} harus berupa bilangan bulat positif")
        return int(raw)

    if mode not in ("auto", "low-resource"):
        raise ValueError("Mode resource tidak dikenal")
    small = mode == "low-resource" or cpus <= 4 or mib <= 9216
    # Host kecil tetap dibatasi RAM. Host besar tidak lagi dipotong empat
    # job; plafon 32 menyisakan ruang untuk host tools pada server raksasa.
    if small:
        cap = 1 if mib < 3584 else 2 if mib < 5632 else 3 if mib < 7168 else 4
    else:
        cap = 32
    jobs = option("JOBS", min(cpus, cap))
    bazel = option("BAZEL_JOBS", min(2, max(1, jobs // 2)) if small else jobs)
    heap = 1024 if mib < 4608 else 1536 if jobs <= 2 or mib < 7168 else 2048
    return jobs, bazel, option("BAZEL_HEAP_MIB", heap) if small or env.get("BAZEL_HEAP_MIB") else 0


if __name__ == "__main__":
    try:
        cpu, ram = capacity()
        print(*budget(cpu, ram, os.getenv("BUILD_MODE", "auto"), os.environ), cpu, ram)
    except ValueError as exc:
        sys.exit(str(exc))
