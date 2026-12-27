# SPDX-License-Identifier: GPL-2.0-only
"""KCFI scanner exit status and coverage reporting."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import scan_cfi_tracepoints as cfi

PAIR = ("hook", "probe", 1, 1, 0, 8, ".data")


class CfiScanner(unittest.TestCase):
    def scan(self, pairs, broken=False):
        def elf(path):
            if Path(path).name == "bad.ko":
                raise cfi.ElfError("not an ELF file")
            return SimpleNamespace(symbols=[], sections=[])

        def scan_module(*args):
            # In addition to any complete pairs, one name has no callback.
            return list(pairs), len(pairs) + 1, 1, [("other", ".data", 16)]

        out, err = StringIO(), StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "probe.ko").touch()
            if broken:
                (Path(tmp) / "bad.ko").touch()
            argv = ["scan", "--vmlinux", "vmlinux", "--modules", tmp, "--verbose"]
            with patch.multiple(cfi, Elf=elf, scan_module=scan_module), \
                    patch("sys.argv", argv), redirect_stdout(out), redirect_stderr(err):
                status = cfi.main()
        return status, out.getvalue(), err.getvalue()

    def test_only_compared_callbacks_count(self):
        status, output, _ = self.scan([PAIR])
        self.assertEqual(status, 0)
        self.assertIn("pairs checked: 1, unpaired names: 1, mismatches: 0", output)

    def test_unpaired_only_is_not_coverage(self):
        status, output, _ = self.scan([])
        self.assertNotEqual(status, 0)
        self.assertIn("pairs checked: 0, unpaired names: 1", output)

    def test_successful_pair_cannot_mask_unreadable_module(self):
        status, output, errors = self.scan([PAIR], broken=True)
        self.assertNotEqual(status, 0)
        self.assertIn("OK ", output)
        self.assertRegex(errors, r"SKIP .*bad\.ko")
