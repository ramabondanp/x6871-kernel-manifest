#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Regression checks for the ordered tools/module_list.py packaging inputs."""

import hashlib
from pathlib import Path
import runpy
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from module_list import read_module_list


# Expanded entries, in order, at 709f4ec; not hashes of source text or .ko files.
# Keep duplicates and paths. Review order changes before replacing a digest.
BASELINE = {
    "modules.load": (165, "820511916f361c2589f127ec0f2b336b13cc51a70ac014b2e857e2efb2a2a543"),
    "modules.load.recovery": (215, "2aa80b9b78ae5bde8a8659aa545e27155651fb4caa3c2afc8915edf7c5b9772f"),
    "dlkm/odm_dlkm/modules.load": (57, "d4be951a94ecfc15dac3bbf4c70f10b8afb67a414f15ec2403d93674d4d2a4bc"),
    "dlkm/vendor_dlkm/modules.load": (192, "73eb5f57a818a4e8a68d856ea041ebeb7b2d2096bfada1c4e81bb5a84f8d2c73"),
    "dlkm/odm_dlkm/modules.txt": (57, "1e2de994bf9c443b736e61ec23de4d9b727f20b0875fa0f1ac9e21ebbbda7282"),
    "dlkm/vendor_dlkm/modules.txt": (210, "bf86f2d8a04fbdaa5a92d23bdc85c7b7941041108938e825e5de48e7e5e7d168"),
    "recovery-modules.txt": (221, "f8a69943b67de95ad72e91b44a234127e41b026a3e50d8d1fd3ec0eb98521b32"),
    "stage2-modules.txt": (13, "b81708ed17f40bb646649505038fc08d1825b4e405ace02f6aaa9b8263fb280f"),
    "ondemand-modules.txt": (4, "acfc2ef95c84a06fce90037f3d62699a63c9481429f20138124fadb79d5c0a2b"),
}


def fingerprint(entries):
    return len(entries), hashlib.sha256(
        "".join(f"{entry}\n" for entry in entries).encode("utf-8")
    ).hexdigest()


class ModuleOrderTests(unittest.TestCase):
    def test_x6871_expanded_inputs(self):
        for name, expected in BASELINE.items():
            with self.subTest(name=name):
                entries = read_module_list(ROOT / "devices/x6871" / name, basename_only=False)
                self.assertEqual(fingerprint(entries), expected)

    def test_recovery_staging_load_lists(self):
        resolve_load_list = runpy.run_path(
            str(ROOT / "tools/repack/stage-recovery-modules.py")
        )["resolve_load_list"]
        profile = ROOT / "devices/x6871"
        present = set(read_module_list(profile / "recovery-modules.txt"))
        for name in ("modules.load", "modules.load.recovery"):
            with self.subTest(name=name):
                entries = resolve_load_list(str(profile / name), present)
                self.assertEqual(fingerprint(entries), BASELINE[name])

    def test_verifier_rejects_empty_x6871_load_lists(self):
        check_load_and_dep = runpy.run_path(
            str(ROOT / "tools/verify-kmi-abi.py")
        )["check_load_and_dep"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("probe.ko", "single_boot_dlkm.ko"):
                (root / name).touch()
            (root / "modules.dep").write_text(
                "/lib/modules/probe.ko:\n/lib/modules/single_boot_dlkm.ko:\n"
            )
            (root / "modules.load").write_text("single_boot_dlkm.ko\n")
            (root / "modules.load.recovery").write_text("\n")
            (root / "single_boot_batch.load").write_text("probe.ko\n")
            (root / "single_boot_post_vendor.load").write_text("# empty\n")
            errors = []
            check_load_and_dep("single_boot", root, "x6871", errors)
            self.assertEqual(errors, [
                "single_boot/modules.load.recovery: no modules to load",
                "single_boot/single_boot_post_vendor.load: no modules to load",
            ])

    def test_x6871_dlkm_requires_a_runtime_load_entry(self):
        check = runpy.run_path(str(ROOT / "tools/verify-kmi-abi.py"))["check_load_and_dep"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "probe.ko").touch()
            for part in ("vendor_dlkm", "odm_dlkm"):
                (root / "modules.dep").write_text(f"/{part}/lib/modules/probe.ko:\n")
                for content in ("", "  # comment\n\n", "probe.ko\n"):
                    with self.subTest(part=part, content=content):
                        (root / "modules.load").write_text(content)
                        errors = []
                        check(part, root, "x6871", errors)
                        expected = [] if "probe.ko" in content else [f"{part}/modules.load: no modules to load"]
                        self.assertEqual(errors, expected)

    def test_order_sensitive_even_if_membership_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, board = root / "base", root / "board"
            base.write_text("path/first.ko\nlast.ko\n")
            board.write_text("@include base\n@before last.ko new.ko\n")
            original = read_module_list(board, basename_only=False)
            self.assertEqual(original, ["path/first.ko", "new.ko", "last.ko"])
            board.write_text("@include base\n@after last.ko new.ko\n")
            after = read_module_list(board, basename_only=False)
            self.assertEqual(after, ["path/first.ko", "last.ko", "new.ko"])
            self.assertCountEqual(original, after)
            self.assertNotEqual(fingerprint(original), fingerprint(after))

    def test_missing_anchor_rejected_in_both_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "base").write_text("one.ko\n")
            for directive in ("@before", "@after"):
                for basename_only in (True, False):
                    with self.subTest(directive=directive, basename_only=basename_only):
                        (root / "board").write_text(
                            f"@include base\n{directive} missing.ko new.ko\n"
                        )
                        with self.assertRaisesRegex(ValueError, r"board:2: .*missing\.ko"):
                            read_module_list(root / "board", basename_only=basename_only)


if __name__ == "__main__":
    unittest.main()
