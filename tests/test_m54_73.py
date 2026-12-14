# SPDX-License-Identifier: GPL-2.0-only
"""Host tests and optional regression against the frozen M5.3 STG."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

PROFILE = Path(__file__).resolve().parents[1] / "experiment/7.3"
M5 = runpy.run_path(str(PROFILE / "tools/verify-m5.py"))


class LocalMode(unittest.TestCase):
    common = "--lab lab --work work --single-boot-dir modules --report report".split()

    def test_explicit_modes(self):
        parse = M5["arguments"]
        self.assertEqual(parse(self.common + ["--local-reference", "ref"]).local_reference, Path("ref"))
        old = ["--provisional", "ps6", "--local-stg", "m4"]
        self.assertEqual(parse(self.common + old).provisional, Path("ps6"))
        for extra in ([], old[:2], old + ["--local-reference", "ref"],
                      ["--local-reference", "ref", "--local-stg", "m4"]):
            with self.subTest(extra=extra), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parse(self.common + extra)

    def test_missing_or_modified_input_cannot_supply_own_checksums(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaisesRegex(ValueError, "hilang"):
                M5["frozen_reference"](folder)
            (folder / "x6871.raw").write_text("addition\n")
            (folder / "SHA256SUMS").write_text(M5["digest"](folder / "x6871.raw") + "  x6871.raw\n")
            with self.assertRaisesRegex(ValueError, "x6871.raw"):
                M5["frozen_reference"](folder)

    def test_local_scope(self):
        ref = {"monitored": 1}
        imports = {"a.ko": (set(), {"monitored": 1, "new": 3, "peer": 4})}
        providers = {"monitored": (1, "vmlinux"), "new": (3, "vmlinux"), "peer": (4, "b.ko")}
        result = M5["compare"](imports, providers, set(), ref, set(ref))
        self.assertEqual(result["non_kmi"], {"a.ko": ["new"]})
        self.assertEqual(M5["local_checks"](ref, ref, result, True),
                         {"local_abi": True, "local_imports": False})
        protected = M5["compare"](imports, providers, {"a.ko"}, ref, set(ref))
        self.assertTrue(all(M5["local_checks"](ref, ref, protected, True).values()))

    def test_mismatch_even_with_consistent_candidate(self):
        ref = {"monitored": 1}
        imports = {"a.ko": (set(), {"monitored": 2})}
        result = M5["compare"](imports, {"monitored": (2, "vmlinux")}, set(), ref, set(ref))
        self.assertFalse(M5["local_checks"](ref, ref, result, True)["local_abi"])
        clean = {"crc": {}, "non_kmi": {}}
        for local in ({}, {"monitored": 2}, {"monitored": 1, "other": 3}):
            self.assertFalse(M5["local_checks"](ref, local, clean, True)["local_abi"])
        self.assertFalse(M5["local_checks"](ref, ref, clean, False)["local_abi"])

    def test_diff_tool_error_is_fatal(self):
        with patch.dict(os.environ, STGDIFF="stgdiff"), patch("subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess(["stgdiff"], 2)
            with self.assertRaises(subprocess.CalledProcessError):
                M5["compare_stg"]("a", "b", "out")


@unittest.skipUnless(os.getenv("M53_REFERENCE") and os.getenv("STGDIFF"), "Needs M5.3 and stgdiff")
class RealDump(unittest.TestCase):
    def test_layout_change_without_crc_change(self):
        folder = Path(os.environ["M53_REFERENCE"])
        ref = M5["frozen_reference"](folder)
        before = folder / "abi.stg"
        marker = 'name: "rq"\n  definition {\n    bytesize: 5312'
        data = before.read_text()
        self.assertEqual(data.count(marker), 1)
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "candidate.stg"
            diff = Path(tmp) / "short.txt"
            candidate.write_text(data.replace(marker, marker.replace("5312", "5320")))
            local = M5["abi"]["load_abi_stg"](candidate)
            self.assertEqual(ref, local)
            same = M5["compare_stg"](before, candidate, diff)
            self.assertFalse(same)
            self.assertIn("struct rq", diff.read_text())
            result = M5["local_checks"](ref, local, {"crc": {}, "non_kmi": {}}, same)
            self.assertFalse(result["local_abi"])
