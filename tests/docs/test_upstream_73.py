# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the manual audit with isolated Git histories."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[2] / "tools/check-upstream.py"


class UpstreamAudit(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-C", self.repo, *args], text=True).strip()

    def commit(self, subject, filename, content):
        (self.repo / filename).write_text(content + "\n")
        self.git("add", filename)
        self.git("commit", "-qm", subject)
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "audit@example.org")
        self.git("config", "user.name", "Audit")
        self.git("config", "commit.gpgsign", "false")
        self.old = self.commit("old", "base", "old")
        self.base = self.commit("lts", "lts", "fix")
        self.git("checkout", "-qb", "linux", self.old)
        self.source = self.commit("test", "f", "one")
        self.git("tag", "v9.1-rc1")
        self.git("checkout", "-qb", "fork", self.base)
        self.msg = f"UPSTREAM: test\n\n(cherry picked from commit {self.source})"
        self.commit(self.msg, "f", "one")
        self.doc = self.repo / "inventory.md"
        self.row = (f"| [`{self.source[:12]}`](https://github.com/torvalds/linux/commit/{self.source}) "
                    "| test | mainline | Active |\n")

    def audit(self, expected, text="", row=None, extra=()):
        self.doc.write_text(self.row if row is None else row)
        proc = subprocess.run([sys.executable, TOOL, "--common", self.repo, "--linux",
                               self.repo, "--linux-tip", "linux", "--doc", self.doc,
                               "--base", self.base, "--lts-from", self.old, "--head", "HEAD",
                               *extra],
                              text=True, capture_output=True)
        self.assertEqual(proc.returncode, expected, proc.stderr)
        self.assertIn(text, proc.stderr)

    def test_release(self):
        self.audit(0)
        self.git("tag", "v9.1", "linux")
        self.audit(1, "riwayat lokal v9.1")
        self.audit(0, row=self.row.replace("mainline", "v9.1"),
                   extra=("--next-release", "v9.2"))

    def test_next_release(self):
        self.audit(0, row=self.row.replace("mainline", "v9.2"),
                   extra=("--next-release", "v9.2"))
        self.audit(1, "riwayat lokal v9.2", row=self.row.replace("mainline", "v9.3"),
                   extra=("--next-release", "v9.2"))
        self.audit(2, "--next-release", extra=("--next-release", "9.2"))

    def test_rebase(self):
        self.git("checkout", "-qb", "rebased", self.base)
        self.commit(self.msg + "\n\nRebased", "f", "one")
        self.audit(0)

    def test_dropped(self):
        self.git("checkout", "-qb", "dropped", self.base)
        self.commit("ANDROID: other", "other", "x")
        self.audit(1, "tidak ada di fork")
        merged = self.row.replace("Active", "Merged in LTS")
        self.audit(1, "Tidak ada patch aktif", row=merged)
        self.git("checkout", "-q", "fork")
        self.audit(1, "masih ada di fork", row=merged)

    def test_unrecorded(self):
        self.commit(f"UPSTREAM: other\n\n(cherry picked from commit {'a' * 40})", "other", "x")
        self.audit(1, "Belum tercatat")

    def test_duplicate(self):
        self.commit("ANDROID: undo", "f", "zero")
        self.git("rm", "-q", "f")
        self.git("commit", "-qm", "ANDROID: remove")
        self.commit(self.msg + "\n\nAgain", "f", "one")
        self.audit(1, "Duplikat upstream")
        self.audit(1, "Duplikat patch")

    def test_invalid(self):
        self.audit(2, "Tautan SHA", self.row.replace(self.source[:12], "xyz", 1))
        self.audit(2, "Duplikat SHA", self.row * 2)
        self.audit(1, "subjek berbeda", self.row.replace("| test |", "| wrong |"))
        self.commit("BACKPORT: invalid", "extra", "x")
        self.audit(1, "trailer cherry-pick")

    def test_lts(self):
        self.git("rm", "-q", "lts")
        self.git("commit", "-qm", "ANDROID: revert")
        self.commit(self.msg, "lts", "fix")
        self.audit(1, "Kandidat sudah masuk LTS")
