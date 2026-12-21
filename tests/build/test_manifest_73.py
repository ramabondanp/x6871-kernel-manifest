#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Regression checks for the X6871 7.3 manifest, without a Repo checkout."""

from pathlib import Path
import runpy
import unittest
import xml.etree.ElementTree as ET

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
VERIFIER = runpy.run_path(str(PROFILE / "tools/build/verify-manifest.py"))
projects = VERIFIER["projects"]
compare = VERIFIER["compare"]


class Manifest73Tests(unittest.TestCase):
    def test_pinned_profile(self):
        overlay = ET.parse(PROFILE / "local_manifest-7.3.xml").getroot()
        inherited = {p.attrib["name"]: p.attrib["name"] for p in overlay.findall("extend-project")}
        pins = projects(overlay, inherited)
        self.assertEqual(len(pins), 52)
        self.assertEqual(pins["common"]["name"], "android_kernel_common-7.3.git")
        self.assertIsNotNone(overlay.find("remove-project[@name='kernel/common']"))
        self.assertEqual(overlay.find("remote[@name='alps']").get("fetch"), "https://github.com/ramabondanp")
        self.assertEqual(pins["kernel/build"]["upstream"], "refs/heads/main-kernel-2027")
        self.assertIn("platform/prebuilts/rust-toolchain/linux-musl-x86", pins)
        self.assertNotIn("platform/prebuilts/rust-toolchain/linux-x86", pins)
        for path in ("common", "kernel_device_modules-7.3", "vendor/mediatek/kernel_modules"):
            branch = "x6871-android18-7.3"
            self.assertEqual(pins[path]["upstream"], "refs/heads/" + branch)
            self.assertEqual(pins[path]["dest-branch"], branch)
            self.assertEqual(pins[path]["remote"], "alps")
        removed = {p.attrib["name"] for p in overlay.findall("remove-project")}
        self.assertNotIn("kernel/common-modules/wonder", removed)
        self.assertNotIn("platform/external/ltp", removed)

    def test_common_pins_require_distinct_commits(self):
        overlay = ET.parse(PROFILE / "local_manifest-7.3.xml").getroot()
        fork, aosp = VERIFIER["common_pins"](overlay)
        self.assertNotEqual(fork, aosp)
        project = overlay.find("project[@path='common']")
        base = project.find("annotation[@name='x-aosp-revision']")
        for value in ("main", fork, ""):
            base.set("value", value)
            with self.assertRaisesRegex(ValueError, "AOSP"):
                VERIFIER["common_pins"](overlay)
        project.remove(base)
        with self.assertRaisesRegex(ValueError, "AOSP"):
            VERIFIER["common_pins"](overlay)

    def test_sparse_overlay_only_selects_clang_paths(self):
        overlay = ET.parse(PROFILE / "sparse-clang.xml").getroot()
        self.assertEqual([node.tag for node in overlay], ["extend-project"])
        clang = overlay[0]
        self.assertEqual(clang.attrib, {"name": "platform/prebuilts/clang/host/linux-x86"})
        paths = {p.attrib["path"] for p in clang.findall("sparse-path")}
        self.assertEqual(paths, {"clang-r596125", "kleaf"})

    def test_inherited_path_and_checkout_drift(self):
        pin = ET.fromstring('<manifest><extend-project name="kernel/common"/></manifest>')
        pin[0].set("revision", "a" * 40)
        expected = projects(pin, {"kernel/common": "common"})
        repo = ET.fromstring('<manifest><project name="kernel/common" path="common"/></manifest>')
        repo[0].set("revision", "a" * 40)
        compare(expected, projects(repo), "Checkout")
        for attr, value in (("path", "common-6.18"), ("revision", "b" * 40),
                            ("upstream", "refs/heads/android17-6.18-lts")):
            with self.subTest(attr=attr):
                changed = ET.fromstring(ET.tostring(repo))
                changed[0].set(attr, value)
                with self.assertRaisesRegex(ValueError, "common"):
                    compare(expected, projects(changed), "Checkout")
        with self.assertRaisesRegex(ValueError, "common"):
            compare(expected, {}, "Checkout")
        with self.assertRaisesRegex(ValueError, "common"):
            compare({}, expected, "Checkout")

    def test_rejects_floating_revision_and_duplicate_path(self):
        repo = ET.fromstring('<manifest><project name="common" revision="main"/></manifest>')
        with self.assertRaisesRegex(ValueError, "SHA"):
            projects(repo)
        repo[0].set("revision", "a" * 40)
        repo.append(repo[0])
        with self.assertRaisesRegex(ValueError, "dua kali"):
            projects(repo)

    def test_full_checkout_allows_only_locked_device_revision(self):
        check = VERIFIER["compare_checkout"]
        device = "kernel_device_modules-7.3"
        minimal = {device: {"revision": "a" * 40, "remote": "alps"},
                   "common": {"revision": "b" * 40}}
        commit = "c" * 40
        full = {**minimal, device: {**minimal[device], "revision": commit}}
        check(minimal, minimal, commit)
        check(minimal, full, commit)
        with self.assertRaisesRegex(ValueError, device):
            check(minimal, full)
        for path, field in ((device, "revision"), (device, "remote"), ("common", "revision")):
            with self.subTest(path=path, field=field):
                drift = {**full, path: {**full[path], field: "d" * 40}}
                with self.assertRaisesRegex(ValueError, path):
                    check(minimal, drift, commit)

    def test_full_checkout_preserves_vendor_metadata(self):
        path = "vendor/mediatek/kernel_modules"
        minimal = {path: {"revision": "a" * 40, "remote": "alps"}}
        updated = {path: {"revision": "b" * 40, "remote": "alps"}}
        check = VERIFIER["compare_checkout"]
        check(minimal, updated, vendor_commit="b" * 40)
        check(minimal, minimal, vendor_commit="b" * 40)
        with self.assertRaisesRegex(ValueError, path):
            check(minimal, updated)
        updated[path]["remote"] = "elsewhere"
        with self.assertRaisesRegex(ValueError, path):
            check(minimal, updated, vendor_commit="b" * 40)
