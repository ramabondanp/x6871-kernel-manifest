# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import runpy
import unittest
from tempfile import TemporaryDirectory

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
m53 = runpy.run_path(str(PROFILE / "tools/historical/review-m53.py"))
review = m53["review"]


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
    def test_historical_package_is_separate_from_active_pin(self):
        audit = m53["audit"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = root / "dist"
            dist.mkdir()
            lock = root / "full.lock"
            lock.write_text("commit=device\nvendor_commit=vendor\n")
            (dist / "full.lock").write_bytes(lock.read_bytes())
            (dist / ".buildinfo").write_text(
                f"profile=M4-experimental\ncommon={m53['M52_PIN']}\n"
                "kernel_commit=device\nvendor_commit=vendor\n"
                "kernel_dirty_files=0\nvendor_dirty_files=0\nboot_bytes=4\n")
            (dist / audit["pack"]["BASE_BOOT_NAME"]).write_bytes(b"boot")
            audit["pack"]["write_checksums"](dist)
            check = audit["check_package"]
            check(dist, pin=m53["M52_PIN"], lock_path=lock, require_target=False)
            with self.assertRaisesRegex(ValueError, "Pin M4"):
                check(dist, require_target=False)
            lock.write_text("commit=other\nvendor_commit=vendor\n")
            with self.assertRaisesRegex(ValueError, "Commit modul"):
                check(dist, pin=m53["M52_PIN"], lock_path=lock, require_target=False)

    def test_reviewed_scope(self):
        import csv
        import hashlib

        root = PROFILE / "abi/x6871"
        hashes = {name: sha for sha, name in
                  (row.split() for row in (root / "SHA256SUMS").read_text().splitlines())}
        self.assertEqual(set(hashes), {"x6871.raw", "consumers.tsv"})
        for name in ("x6871.raw", "consumers.tsv"):
            self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), hashes[name])
        names = (root / "x6871.raw").read_text().splitlines()
        self.assertEqual(names, sorted(set(names)))
        self.assertEqual(len(names), 1081)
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
        self.assertIn(("__tracepoint_android_vh_rust_binder_oneway", "trans_sched.ko"), edges)
        for suffix in ("inherit_priority", "release_priority"):
            symbol = "__tracepoint_android_vh_rust_binder_" + suffix
            self.assertEqual({owner for hook, owner in edges if hook == symbol},
                             {"task_turbo.ko", "vip_engine.ko"})
        for suffix in ("transaction_init", "set_priority", "restore_priority"):
            self.assertNotIn("__tracepoint_android_vh_rust_binder_" + suffix, names)
        self.assertEqual(len(edges), 3171)
        self.assertIn(("task_is_blocked", "scheduler.ko"), edges)
        self.assertEqual(len({u for _, u in edges}), 325)
        self.assertIn(("drm_atomic_helper_unprepare_planes", "mediatek_drm_v1.ko"), edges)
        uidgid_modules = {
            "blocktag.ko", "mtk-mmc-dbg.ko", "mtk_hcp_isp71.ko",
            "mtk_heap_debug.ko", "pinctrl-mtk-common-v2_debug.ko",
            "ufs-mediatek-dbg.ko",
        }
        for symbol in ("init_user_ns", "make_kgid", "make_kuid"):
            self.assertEqual({owner for name, owner in edges if name == symbol},
                             uidgid_modules)
