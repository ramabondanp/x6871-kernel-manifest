# SPDX-License-Identifier: GPL-2.0-only
"""Pemeriksaan pra-instalasi 165SP09 pada bukti firmware dan perangkat tiruan."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

PROFILE = Path(__file__).resolve().parents[2] / "profiles/7.3"
TOOL = PROFILE / "tools/single-boot/check-preinstall.py"
CHECK = runpy.run_path(str(TOOL))
PACK = runpy.run_path(str(PROFILE / "tools/single-boot/pack.py"))
target = PACK["read_config"]()


def valid_properties():
    values = {
        "ro.product.device": target["product"],
        "ro.product.model": target["model"],
        "ro.build.display.id": target["firmware_build"],
        "ro.build.version.incremental": target["firmware_incremental"],
        "ro.build.version.security_patch": target["security_patch"],
        "ro.vendor.build.security_patch": target["security_patch"],
    }
    for name in CHECK["PARTITIONS"]:
        values[f"ro.{name}.build.version.incremental"] = target[f"partition_{name}"]
    return values


DUMP_MAP = (
    ("tr_manifest/build.prop", ("ro.product.device", "ro.product.model",
                                "ro.build.display.id", "ro.build.version.incremental")),
    ("system/system/build.prop", ("ro.system.build.version.incremental",
                                  "ro.build.version.security_patch")),
    ("vendor/build.prop", ("ro.vendor.build.version.incremental",
                           "ro.vendor.build.security_patch")),
    ("odm/etc/build.prop", ("ro.odm.build.version.incremental",)),
    ("product/etc/build.prop", ("ro.product.build.version.incremental",)),
    ("system_ext/etc/build.prop", ("ro.system_ext.build.version.incremental",)),
    ("vendor_dlkm/etc/build.prop", ("ro.vendor_dlkm.build.version.incremental",)),
    ("odm_dlkm/etc/build.prop", ("ro.odm_dlkm.build.version.incremental",)),
    ("system_dlkm/etc/build.prop", ("ro.system_dlkm.build.version.incremental",)),
)


def write_dump(root, values):
    for relative, keys in DUMP_MAP:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{key}={values.get(key, '')}\n" for key in keys))


class Preinstall(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dump = self.root / "dump"
        self.values = valid_properties()
        write_dump(self.dump, self.values)

    def run_tool(self, *args):
        return subprocess.run([sys.executable, "-B", str(TOOL), *args],
                              capture_output=True, text=True)

    def reject(self, *args, message):
        result = self.run_tool(*args)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("GAGAL:", result.stderr)
        self.assertRegex(result.stderr, message)

    def test_matching_dump_and_evidence_pass(self):
        result = self.run_tool("--dump", str(self.dump), "--slot", "_a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("LULUS target=165SP09", result.stdout)
        self.assertNotIn("PERINGATAN", result.stderr)
        self.assertIn("slot=_a", result.stdout)
        evidence = self.root / "evidence.json"
        evidence.write_text(json.dumps({"slot": "_b", "properties": self.values}))
        result = self.run_tool("--evidence", str(evidence), "--slot", "_b")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("slot=_b", result.stdout)

    def test_older_firmware_passes_for_boot_only(self):
        old = {
            "ro.build.display.id": "X6871-16.3.0.155SP20(OP008PF001AZ)",
            "ro.build.version.incremental": "301550057",
            "ro.build.version.security_patch": "2026-09-05",
            "ro.vendor.build.security_patch": "2026-09-05",
            "ro.system.build.version.incremental": "301550094",
            "ro.vendor.build.version.incremental": "301550094",
            "ro.odm.build.version.incremental": "301550049",
            "ro.product.build.version.incremental": "301550094",
            "ro.system_ext.build.version.incremental": "301550094",
            "ro.vendor_dlkm.build.version.incremental": "301550094",
            "ro.odm_dlkm.build.version.incremental": "301550049",
            "ro.system_dlkm.build.version.incremental": "301550094",
        }
        args = ("--dump", str(self.dump), "--slot", "_a")
        for build in ("155SP20(OP008PF001AZ)", "155SP08(OP007PF001AZ)"):
            with self.subTest(build=build):
                write_dump(self.dump, {**self.values, **old,
                                       "ro.build.display.id": "X6871-16.3.0." + build})
                result = self.run_tool(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("LULUS TERBATAS target=165SP09", result.stdout)
                self.assertIn("PERINGATAN: target paket 165SP09", result.stderr)
        for key, value, message in (
                ("ro.build.display.id", "X6871-16.3.0.145SP20(OP008PF001AZ)", "Target firmware berbeda"),
                ("ro.build.display.id", "X6871-15.3.0.155SP20(OP008PF001AZ)", "Target firmware berbeda"),
                ("ro.build.display.id", "X9999-16.3.0.155SP20(OP008PF001AZ)", "Model salah"),
                ("ro.vendor.build.version.incremental", "301650065", "Partisi campuran"),
                ("ro.product.device", "Infinix-X9999", "Perangkat salah")):
            with self.subTest(key=key, value=value):
                write_dump(self.dump, {**self.values, **old, key: value})
                self.reject(*args, message=message)

    def test_empty_version_is_rejected(self):
        write_dump(self.dump, {**self.values, "ro.build.display.id": ""})
        self.reject("--dump", str(self.dump), "--slot", "_a",
                    message="Identitas kosong atau hilang: ro.build.display.id")

    def test_wrong_model_is_rejected(self):
        write_dump(self.dump, {**self.values, "ro.product.device": "Infinix-X9999"})
        self.reject("--dump", str(self.dump), "--slot", "_a", message="Perangkat salah")
        write_dump(self.dump, {**self.values, "ro.product.model": "Infinix X9999"})
        self.reject("--dump", str(self.dump), "--slot", "_a", message="Model salah")

    def test_full_build_id_must_match(self):
        for build in ("X6871-16.4.0.165SP09(OP007PF001AZ)",
                      "X9999-16.3.0.165SP09(OP007PF001AZ)"):
            with self.subTest(build=build):
                write_dump(self.dump, {**self.values, "ro.build.display.id": build})
                self.reject("--dump", str(self.dump), "--slot", "_a",
                            message="Target firmware berbeda")

    def test_unverified_op_is_rejected(self):
        write_dump(self.dump, {**self.values,
                               "ro.build.display.id": "X6871-16.3.0.165SP09(OP099PF001AZ)"})
        self.reject("--dump", str(self.dump), "--slot", "_a",
                    message="Target firmware berbeda")

    def test_mixed_partitions_are_rejected(self):
        for name, value in (("vendor", "301550094"), ("odm", "301550049"),
                            ("system", "301550094"), ("system_dlkm", "301550094")):
            with self.subTest(partition=name):
                write_dump(self.dump, {**self.values,
                                       f"ro.{name}.build.version.incremental": value})
                self.reject("--dump", str(self.dump), "--slot", "_a",
                            message=f"Partisi campuran atau berbeda: {name}")
        write_dump(self.dump, {**self.values, "ro.vendor.build.security_patch": "2026-09-05"})
        self.reject("--dump", str(self.dump), "--slot", "_a",
                    message="Patch keamanan berbeda")

    def test_slot_mismatch_and_missing_evidence_are_rejected(self):
        evidence = self.root / "evidence.json"
        evidence.write_text(json.dumps({"slot": "_a", "properties": self.values}))
        self.reject("--evidence", str(evidence), "--slot", "_b",
                    message="Slot evidence _a tidak cocok slot aktif _b")
        evidence.write_text(json.dumps({"slot": "x", "properties": self.values}))
        self.reject("--evidence", str(evidence), message="Slot evidence tidak valid")
        missing = dict(self.values)
        missing.pop("ro.vendor.build.security_patch")
        evidence.write_text(json.dumps({"slot": "_a", "properties": missing}))
        self.reject("--evidence", str(evidence),
                    message="Identitas kosong atau hilang: ro.vendor.build.security_patch")

    def test_usage_and_bad_evidence_exit_two(self):
        for args in ((), ("--device", "--evidence", str(self.root / "x")),
                     ("--dump", str(self.dump))):
            with self.subTest(args=args):
                result = self.run_tool(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
        bad = self.root / "bad.json"
        bad.write_text("{")
        result = self.run_tool("--evidence", str(bad))
        self.assertEqual(result.returncode, 2, result.stderr)
        (self.dump / "vendor/build.prop").unlink()
        self.reject("--dump", str(self.dump), "--slot", "_a",
                    message="Berkas bukti firmware hilang")

    def test_device_mode_is_read_only_and_checks_slot(self):
        log = self.root / "adb.log"
        values = self.root / "values.json"
        values.write_text(json.dumps({**self.values, "ro.boot.slot_suffix": "_a"}))
        adb = self.root / "adb"
        adb.write_text(
            "#!/usr/bin/env python3\n"
            "import json, sys\n"
            "from pathlib import Path\n"
            f"root = Path({str(self.root)!r})\n"
            "data = json.loads((root / 'values.json').read_text())\n"
            "with (root / 'adb.log').open('a') as log:\n"
            "    log.write(' '.join(sys.argv[1:]) + '\\n')\n"
            "if len(sys.argv) != 4 or sys.argv[1:3] != ['shell', 'getprop']:\n"
            "    sys.exit(9)\n"
            "print(data.get(sys.argv[-1], ''))\n")
        adb.chmod(0o755)
        result = self.run_tool("--device", "--adb", str(adb), "--slot", "_a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("slot=_a", result.stdout)
        calls = log.read_text().splitlines()
        self.assertTrue(calls)
        for call in calls:
            self.assertRegex(call, r"^shell getprop ro\.")
        values.write_text(json.dumps({"ro.boot.slot_suffix": "_b",
                                      **self.values}))
        self.reject("--device", "--adb", str(adb), "--slot", "_a",
                    message="Slot evidence _b tidak cocok slot aktif _a")
        missing_adb = self.root / "no-adb"
        result = self.run_tool("--device", "--adb", str(missing_adb))
        self.assertEqual(result.returncode, 2, result.stderr)

    def test_build_and_package_paths_do_not_require_device(self):
        scripts = (
            "tools/build/kernel.sh", "tools/build/modules.sh", "build-kernelsu.sh", "tools/single-boot/build-single-boot.sh",
            "tools/single-boot/finish.sh", "tools/single-boot/pack.py",
            "tools/audit/verify-m5.py", "tools/audit/audit-m5.sh")
        for name in scripts:
            text = (PROFILE / name).read_text()
            self.assertNotIn("check-preinstall", text, name)
            self.assertNotIn("adb", text, name)
        note = PACK["target_note"](target)
        self.assertIn("Target firmware: 165SP09", note)
        self.assertIn("firmware lengkap ke 165SP09", note)
        self.assertIn("16.3.0.155 hanya untuk uji boot", note)


if __name__ == "__main__":
    unittest.main()
