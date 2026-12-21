# SPDX-License-Identifier: GPL-2.0-only
"""Host tests for local ABI criteria against the active full build."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
M5 = runpy.run_path(str(PROFILE / "tools/abi/verify-m5.py"))


class LocalMode(unittest.TestCase):
    common = "--lab lab --work work --single-boot-dir modules --report report".split()

    def test_explicit_modes(self):
        parse = M5["arguments"]
        local = parse(self.common + ["--local"])
        self.assertTrue(local.local)
        self.assertIsNone(local.provisional)
        diagnostic = parse(self.common + ["--local", "--previous-stg", "previous.stg"])
        self.assertEqual(diagnostic.previous_stg, Path("previous.stg"))
        old = ["--provisional", "ps6", "--local-stg", "m4"]
        self.assertEqual(parse(self.common + old).provisional, Path("ps6"))
        for extra in ([], old[:2], old + ["--local"],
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
        self.assertEqual(len(M5["reviewed_scope"]()), 1077)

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
