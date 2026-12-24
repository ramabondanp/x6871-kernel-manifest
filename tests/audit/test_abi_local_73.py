# SPDX-License-Identifier: GPL-2.0-only
"""Host tests for local ABI criteria against the active full build."""
import contextlib
import csv
import hashlib
import io
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
M5 = runpy.run_path(str(PROFILE / "tools/audit/verify-m5.py"))


class LocalMode(unittest.TestCase):
    common = "--lab lab --work work --single-boot-dir modules --report report".split()

    def test_explicit_modes(self):
        parse = M5["arguments"]
        local = parse(self.common + ["--local"])
        self.assertTrue(local.local)
        self.assertIsNone(local.provisional)
        self.assertFalse(local.with_stg)
        self.assertTrue(parse(self.common + ["--local", "--with-stg"]).with_stg)
        diagnostic = parse(self.common + ["--local", "--previous-stg", "previous.stg"])
        self.assertTrue(diagnostic.with_stg)
        self.assertEqual(diagnostic.previous_stg, Path("previous.stg"))
        old = ["--provisional", "ps6", "--local-stg", "m4"]
        self.assertEqual(parse(self.common + old).provisional, Path("ps6"))
        for extra in ([], old[:2], old + ["--local"], old + ["--with-stg"],
                      old + ["--previous-stg", "previous.stg"],
                      ["--local", "--local-stg", "m4"],
                      ["--local", "--provisional", "ps6", "--local-stg", "m4"]):
            with self.subTest(extra=extra), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parse(self.common + extra)

    def test_allowlist_cannot_supply_own_checksums(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaisesRegex(ValueError, "hilang"):
                M5["reviewed_scope"](folder)
            (folder / "x6871.raw").write_text("addition\n")
            (folder / "consumers.tsv").write_text("symbol\tprovider\n")
            sums = "".join(f"{M5['digest'](folder / name)}  {name}\n"
                           for name in ("x6871.raw", "consumers.tsv"))
            (folder / "SHA256SUMS").write_text(sums)
            with self.assertRaisesRegex(ValueError, "x6871.raw"):
                M5["reviewed_scope"](folder)
        self.assertEqual(len(M5["reviewed_scope"]()), 1079)

    def test_local_scope_and_stg_consistency(self):
        kmi = {"monitored", "missing_kmi"}
        x6871 = {"monitored", "extra"}
        exports = {"monitored": 1, "extra": 2, "other": 3}
        allowed, names, missing_kmi = M5["local_scope"](kmi, x6871, set(exports))
        self.assertEqual(allowed, {"monitored", "missing_kmi", "extra"})
        self.assertEqual(names, ["extra", "monitored"])
        self.assertEqual(missing_kmi, ["missing_kmi"])
        local = {"extra": 2, "monitored": 1}
        self.assertFalse(M5["stg_consistent"](exports, exports, local, names, missing_kmi))

        allowed, names, missing_kmi = M5["local_scope"]({"monitored", "extra"}, set(), set(exports))
        self.assertEqual(allowed, {"monitored", "extra"})
        self.assertTrue(M5["stg_consistent"](exports, exports, local, names, missing_kmi))
        changed = dict(exports, monitored=9)
        self.assertFalse(M5["stg_consistent"](changed, exports, local, names, missing_kmi))
        self.assertFalse(M5["stg_consistent"](exports, exports, {"monitored": 1}, names, missing_kmi))
        self.assertFalse(M5["stg_consistent"]({}, {}, {}, names, missing_kmi))

    def test_local_scope(self):
        ref = {"monitored": 1}
        imports = {"a.ko": (set(), {"monitored": 1, "new": 3, "peer": 4})}
        providers = {"monitored": (1, "vmlinux"), "new": (3, "vmlinux"), "peer": (4, "b.ko")}
        result = M5["compare"](imports, providers, set(), ref, set(ref))
        self.assertEqual(result["non_kmi"], {"a.ko": ["new"]})
        self.assertEqual(M5["local_checks"](True, result),
                         {"local_abi": True, "local_imports": False})
        protected = M5["compare"](imports, providers, {"a.ko"}, ref, set(ref))
        self.assertTrue(all(M5["local_checks"](True, protected).values()))

    def test_mismatch_even_with_consistent_candidate(self):
        ref = {"monitored": 1}
        imports = {"a.ko": (set(), {"monitored": 2})}
        result = M5["compare"](imports, {"monitored": (2, "vmlinux")}, set(), ref, set(ref))
        self.assertFalse(M5["local_checks"](True, result)["local_abi"])
        clean = {"crc": {}, "non_kmi": {}}
        self.assertTrue(all(M5["local_checks"](True, clean).values()))
        self.assertFalse(M5["local_checks"](False, clean)["local_abi"])

    def test_diff_tool_error_is_fatal(self):
        with patch.dict(os.environ, STGDIFF="stgdiff"), patch("subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess(["stgdiff"], 2)
            with self.assertRaises(subprocess.CalledProcessError):
                M5["compare_stg"]("a", "b", "out")

    def test_diagnostic_difference_is_not_fatal(self):
        with patch.dict(os.environ, STGDIFF="stgdiff"), patch("subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess(["stgdiff"], 4)
            self.assertFalse(M5["compare_stg"]("a", "b", "out"))


class ElfExports(unittest.TestCase):
    def elf(self, base=0):
        data = b"head" + bytes.fromhex("ef cd ab 89")
        section = SimpleNamespace(name="__kcrctab", addr=base, type=1)
        symbols = [SimpleNamespace(name="__ksymtab_sample"),
                   SimpleNamespace(name="__crc_sample", value=base + 4, shndx=1)]
        return SimpleNamespace(symbols=symbols, sections=[None, section],
                               section_bytes_at=lambda sec, pos, size: data[pos:pos + size])

    def test_relative_linked_and_absolute(self):
        for base in (0, 0xffffffc081c7c000):
            self.assertEqual(M5["elf_crcs"](self.elf(base), "file"), {"sample": 0x89abcdef})
        elf = self.elf()
        elf.symbols[1].shndx = 0xfff1
        self.assertEqual(M5["elf_crcs"](elf, "file"), {"sample": 4})

    def test_reject_missing_duplicate_and_invalid_crc(self):
        for index in (0, 1):
            elf = self.elf()
            del elf.symbols[index]
            with self.assertRaisesRegex(ValueError, "berbeda"):
                M5["elf_crcs"](elf, "file")
        elf = self.elf()
        elf.symbols.append(elf.symbols[1])
        with self.assertRaisesRegex(ValueError, "ganda"):
            M5["elf_crcs"](elf, "file")
        for index, value in ((1, 6), (0, 0), (2, 0), (0xfff1, 2**32)):
            elf = self.elf()
            elf.symbols[1].shndx, elf.symbols[1].value = index, value
            with self.assertRaisesRegex(ValueError, "tidak valid"):
                M5["elf_crcs"](elf, "file")

    def test_reject_duplicate_provider(self):
        with patch("runpy.run_path", return_value={"Elf": lambda path: self.elf()}):
            with self.assertRaisesRegex(ValueError, "Ekspor ganda"):
                M5["elf_exports"]([Path("vmlinux"), Path("other.ko")])

    def test_compare_all_exports_and_providers(self):
        expected = {"foo": (1, "vmlinux"), "bar": (2, "driver"), "gone": (0, "old")}
        actual = {"foo": (1, "driver"), "bar": (0, "driver"), "new": (1, "driver")}
        diff = M5["elf_differences"]
        self.assertFalse(any(diff(expected, expected).values()))
        self.assertEqual(diff(actual, expected), dict(changed={"bar": ["0x0", "0x2"]},
                                                    wrong_owner=["foo"], extra=["new"], elf_missing=["gone"]))


class ActiveScope(unittest.TestCase):
    def test_package_must_match_pin_and_lock(self):
        pin = "a" * 40
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = root / "dist"
            dist.mkdir()
            lock = root / "full.lock"
            lock.write_text("commit=device\nvendor_commit=vendor\n")
            (dist / "full.lock").write_bytes(lock.read_bytes())
            (dist / ".buildinfo").write_text(
                f"profile=M4-experimental\ncommon={pin}\n"
                "kernel_commit=device\nvendor_commit=vendor\n"
                "kernel_dirty_files=0\nvendor_dirty_files=0\nboot_bytes=4\n")
            (dist / M5["pack"]["BASE_BOOT_NAME"]).write_bytes(b"boot")
            M5["pack"]["write_checksums"](dist)
            check = M5["check_package"]
            check(dist, pin=pin, lock_path=lock, require_target=False)
            with self.assertRaisesRegex(ValueError, "Pin M4"):
                check(dist, require_target=False)
            lock.write_text("commit=other\nvendor_commit=vendor\n")
            with self.assertRaisesRegex(ValueError, "Commit modul"):
                check(dist, pin=pin, lock_path=lock, require_target=False)

    def test_active_allowlist_matches_consumers(self):
        root = PROFILE / "abi/x6871"
        hashes = {name: sha for sha, name in
                  (row.split() for row in (root / "SHA256SUMS").read_text().splitlines())}
        self.assertEqual(set(hashes), {"x6871.raw", "consumers.tsv"})
        for name in ("x6871.raw", "consumers.tsv"):
            self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), hashes[name])
        names = (root / "x6871.raw").read_text().splitlines()
        self.assertEqual(names, sorted(set(names)))
        self.assertEqual(len(names), 1079)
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
        self.assertEqual(len(edges), 3169)
        self.assertIn(("task_is_blocked", "scheduler.ko"), edges)
        for unused in ("__sched_proxy_exec", "__tracepoint_android_vh_cgroup_set_task"):
            self.assertNotIn(unused, names)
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
