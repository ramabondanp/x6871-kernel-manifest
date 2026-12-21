# SPDX-License-Identifier: GPL-2.0-only
"""Resource budgets, snapshots and safe cold-build paths for X6871."""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
TOOLS = PROFILE / "tools/build"
resources = runpy.run_path(str(TOOLS / "resources.py"))
snapshot = runpy.run_path(str(TOOLS / "snapshot.py"))


class ColdBuild(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_budgets_and_overrides(self):
        budget = resources["budget"]
        self.assertEqual(budget(2, 8192, "auto", {}), (2, 1, 1536))
        self.assertEqual(budget(3, 8192, "auto", {}), (3, 1, 2048))
        self.assertEqual(budget(4, 7629, "auto", {}), (4, 2, 2048))
        self.assertEqual(budget(32, 4096, "auto", {}), (2, 1, 1024))
        self.assertEqual(budget(16, 32768, "low-resource", {}), (4, 2, 2048))
        self.assertEqual(budget(16, 32768, "auto", {}), (16, 16, 0))
        self.assertEqual(budget(192, 131072, "auto", {}), (32, 32, 0))
        self.assertEqual(budget(8, 16384, "auto", {}), (8, 8, 0))
        overrides = {"JOBS": "3", "BAZEL_JOBS": "2", "BAZEL_HEAP_MIB": "1280"}
        self.assertEqual(budget(4, 8192, "auto", overrides), (3, 2, 1280))
        for key in overrides:
            for value in ["-1", "0", "2.5", "1 2", "3g"]:
                with self.assertRaises(ValueError):
                    budget(4, 8192, "auto", {key: value})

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

    def test_snapshot_only_pinned_commit(self):
        src, pack, dst = (self.root / s for s in ("src", "export.pack", "mirror"))
        src.mkdir()

        def git(*args):
            return subprocess.check_output(["git", "-C", src, *args], text=True).strip()

        git("init", "-q")
        for value in ("old", "pinned", "later"):
            (src / "tool").write_text(value)
            git("add", "tool")
            git("-c", "user.name=test", "-c", "user.email=test@example.org",
                "commit", "-qm", "tool")
        (src / "untracked").write_text("private")
        rev = git("rev-parse", "HEAD~")
        snapshot["export_pack"](src, rev, pack)
        project = dict(revision=rev, upstream="refs/heads/target", name="test")
        snapshot["mirror"](pack, project, dst)
        self.assertEqual(git("-C", str(dst), "show", "HEAD:tool"), "pinned")
        self.assertEqual(git("-C", str(dst), "ls-tree", "--name-only", "HEAD"), "tool")
        self.assertEqual(git("-C", str(dst), "rev-list", "--count", "HEAD"), "1")
        pack.write_bytes(pack.read_bytes()[:-1])
        with self.assertRaises(subprocess.CalledProcessError):
            snapshot["mirror"](pack, project, self.root / "bad")

    def test_sync_rejects_existing_workspace(self):
        result = subprocess.run([PROFILE / "sync.sh", self.root], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(self.root.iterdir()), [])

    @unittest.skipUnless(shutil.which("ccache") and shutil.which("clang"), "ccache and clang")
    def test_cache_separate_trees_header_invalidation(self):
        wrapper = self.root / "cache-clang.sh"
        shutil.copy(TOOLS / wrapper.name, wrapper)
        (self.root / "ccache").symlink_to(shutil.which("ccache"))
        config = self.root / "ccache.conf"
        config.write_text(f"cache_dir = {self.root}/cache\ndirect_mode = false\n")
        env = {key: value for key, value in os.environ.items() if not key.startswith("CCACHE_")}

        def compile_c(tree, number):
            src, out = tree / "common", tree / "out"
            src.mkdir(parents=True, exist_ok=True)
            out.mkdir(exist_ok=True)
            if not (out / "source").exists():
                (out / "source").symlink_to(src)
            (src / "value.h").write_text(f"#define NUMBER {number}\n")
            (src / "test.c").write_text('#include "value.h"\nint test(void) {return NUMBER;}\n')
            subprocess.run([wrapper, "-g", f"-fmacro-prefix-map={src}/=", "-c", src / "test.c",
                            "-o", "test.o"], cwd=out, check=True,
                           env=dict(env, srcroot=str(src), CCACHE_DIR=str(self.root / "host")))
            return (out / "test.o").read_bytes()

        a = compile_c(self.root / "m3", 32)
        self.assertEqual(a, compile_c(self.root / "m4", 32))
        self.assertNotEqual(a, compile_c(self.root / "m4", 64))
        self.assertFalse((self.root / "host").exists())
        stats = subprocess.check_output(["ccache", "--print-stats"], text=True,
                                        env=dict(env, CCACHE_CONFIGPATH=str(config)))
        self.assertEqual(dict(line.split() for line in stats.splitlines())["preprocessed_cache_hit"], "1")
