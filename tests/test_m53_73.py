# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import runpy
import unittest

PROFILE = Path(__file__).resolve().parents[1] / "experiment/7.3"
review = runpy.run_path(str(PROFILE / "tools/review-m53.py"))["review"]


class Review(unittest.TestCase):
    def setUp(self):
        self.providers = {"arm": (1, "vmlinux"), "extra": (2, "vmlinux"),
                          "peer": (3, "peer.ko"), "private": (4, "vmlinux")}
        self.imports = {"a.ko": ({"weak"}, {"arm": 1, "extra": 2, "peer": 3, "weak": 5}),
                        "b.ko": (set(), {"extra": 2}),
                        "gki.ko": (set(), {"private": 4, "extra": 2})}

    def scope(self):
        return review(self.imports, self.providers, {"gki.ko"}, {"arm": 1})

    def test_distinct_consumers_and_providers(self):
        self.assertEqual(self.scope(), {"extra": {"a.ko", "b.ko"}})

    def test_missing_provider(self):
        del self.providers["peer"]
        with self.assertRaisesRegex(ValueError, "tanpa penyedia"):
            self.scope()

    def test_protection_does_not_hide_mismatch(self):
        self.providers["private"] = (5, "vmlinux")
        with self.assertRaisesRegex(ValueError, "CRC lokal"):
            self.scope()

    def test_arm64_reference_mismatch(self):
        with self.assertRaisesRegex(ValueError, "CRC arm64"):
            review(self.imports, self.providers, set(), {"arm": 9})


class FrozenScope(unittest.TestCase):
    def test_reviewed_scope(self):
        import csv
        import hashlib

        root = PROFILE / "abi/x6871"
        hashes = {name: sha for sha, name in
                  (row.split() for row in (root / "SHA256SUMS").read_text().splitlines())}
        self.assertEqual(set(hashes), {"x6871.raw", "consumers.tsv", "abi_symbollist", "abi.stg"})
        for name in ("x6871.raw", "consumers.tsv"):
            self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), hashes[name])
        names = (root / "x6871.raw").read_text().splitlines()
        self.assertEqual(names, sorted(set(names)))
        self.assertEqual(len(names), 1073)
        with (root / "consumers.tsv").open() as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(names, [r["symbol"] for r in rows])
        edges = set()
        for row in rows:
            self.assertEqual(row["provider"], "vmlinux")
            self.assertRegex(row["crc_m4"], r"^0x[0-9a-f]{8}$")
            users = row["consumers"].split(",")
            self.assertEqual(users, sorted(set(users)))
            for user in users:
                self.assertTrue(user.endswith(".ko"))
                edges.add((row["symbol"], user))
        self.assertEqual(len(edges), 3148)
        self.assertEqual(len({u for _, u in edges}), 324)
