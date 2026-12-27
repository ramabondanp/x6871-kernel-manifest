# SPDX-License-Identifier: GPL-2.0-only
"""Job limits from host, cgroup and user settings."""
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[2] / "profiles/7.3"
TOOLS = PROFILE / "tools/build"
resources = runpy.run_path(str(TOOLS / "resources.py"))


class ResourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_budgets_and_overrides(self):
        budget = resources["budget"]
        for cpus, mib, mode, expected in ((2, 8192, "auto", 2), (4, 7629, "auto", 4),
                                          (32, 4096, "auto", 2), (16, 32768, "low-resource", 4),
                                          (16, 32768, "auto", 16), (192, 131072, "auto", 32)):
            with self.subTest(cpus=cpus, mib=mib, mode=mode):
                self.assertEqual(budget(cpus, mib, mode, {}), expected)
        self.assertEqual(budget(4, 8192, "auto", {"JOBS": "3"}), 3)
        for value in ("-1", "0", "2.5", "1 2", "3g"):
            with self.assertRaises(ValueError):
                budget(4, 8192, "auto", {"JOBS": value})

    @patch("os.sched_getaffinity", return_value=set(range(8)))
    def test_ancestor_quota_and_memory(self, affinity):
        proc, cg = self.root / "proc", self.root / "cg"
        (proc / "self").mkdir(parents=True)
        (proc / "meminfo").write_text("MemTotal: 32768000 kB\n")
        (proc / "self/cgroup").write_text("0::/parent/child\n")
        (cg / "parent/child").mkdir(parents=True)
        (cg / "parent/child/cpu.max").write_text("max 100000")
        (cg / "parent/cpu.max").write_text("250000 100000")
        (cg / "memory.max").write_text(str(8192 << 20))
        self.assertEqual(resources["capacity"](proc, cg), (2, 8192))
        (proc / "self/cgroup").write_text("1:cpu,cpuacct:/job\n2:memory:/job\n")
        (cg / "cpu,cpuacct/job").mkdir(parents=True)
        (cg / "memory/job").mkdir(parents=True)
        (cg / "cpu,cpuacct/job/cpu.cfs_quota_us").write_text("300000")
        (cg / "cpu,cpuacct/job/cpu.cfs_period_us").write_text("100000")
        (cg / "memory/job/memory.limit_in_bytes").write_text(str(4096 << 20))
        self.assertEqual(resources["capacity"](proc, cg), (3, 4096))
