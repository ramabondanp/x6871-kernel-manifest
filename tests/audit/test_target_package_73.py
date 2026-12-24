# SPDX-License-Identifier: GPL-2.0-only
"""Metadata target 165SP09 pada paket Single Boot 7.3."""
from pathlib import Path
import runpy
import tempfile
import unittest

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
PACK = runpy.run_path(str(PROFILE / "tools/single-boot/pack.py"))
AUDIT = runpy.run_path(str(PROFILE / "tools/audit/verify-m5.py"))
EXPORT = runpy.run_path(str(PROFILE / "tools/single-boot/export-boot.py"))
PIN = AUDIT["PIN"]


class TargetPackage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dist = Path(tmp.name)
        self.target = PACK["read_target"]()
        lock = PROFILE / "full.lock"
        (self.dist / "full.lock").write_bytes(lock.read_bytes())
        pins = dict(row.split("=", 1) for row in lock.read_text().splitlines() if "=" in row)
        self.fields = dict(
            profile="M4-experimental", **self.target, common=PIN,
            kernel_commit=pins["commit"], vendor_commit=pins["vendor_commit"],
            kernel_dirty_files="0", vendor_dirty_files="0", boot_bytes="4")
        self.info = self.dist / ".buildinfo"
        self.base = self.dist / PACK["BASE_BOOT_NAME"]
        self.ksu = self.dist / PACK["KERNELSU_BOOT_NAME"]
        self.base.write_bytes(b"boot")

    def write_package(self, note=True):
        self.info.write_text("".join(f"{key}={value}\n" for key, value in self.fields.items()))
        if note:
            (self.dist / PACK["TARGET_NOTE_NAME"]).write_text(
                PACK["target_note"](self.fields))
        PACK["write_checksums"](self.dist)

    def export_fixture(self, ksu=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fields.update(kernel_release=f"7.3.5-android18-0-g{PIN[:12]}-x6871-rama982-4k",
                           packed_utc="20261220-0941")
        if ksu:
            self.fields["kernelsu_ramdisk_bytes"] = "1"
            self.ksu.write_bytes(b"root")
        self.write_package()
        return Path(tmp.name), dict(checks=dict.fromkeys(EXPORT["LOCAL_CHECKS"], True),
                                    package_sha256=PACK["sha"](self.dist / "SHA256SUMS"))

    def test_export_variants_and_repack(self):
        dest, report = self.export_fixture(ksu=True)
        base = dest / "boot-x6871-rama982-7.3.5-20261220-0941.img"
        ksu = dest / "boot-x6871-rama982-7.3.5-20261220-0941-ksu.img"
        for _ in range(2):
            EXPORT["export_images"](self.dist, report, dest)
        self.assertEqual(set(dest.iterdir()), {base, ksu})
        self.assertEqual(base.read_bytes(), b"boot")
        self.assertEqual(ksu.read_bytes(), b"root")
        self.fields["kernelsu_packed_utc"] = "20261221-1830"
        self.write_package()
        with self.assertRaisesRegex(ValueError, "tidak cocok"):
            EXPORT["export_images"](self.dist, report, dest)
        report["package_sha256"] = PACK["sha"](self.dist / "SHA256SUMS")
        EXPORT["export_images"](self.dist, report, dest)
        self.assertTrue((dest / "boot-x6871-rama982-7.3.5-20261221-1830-ksu.img").exists())

    def test_export_collision_and_gates(self):
        dest, report = self.export_fixture()
        export = EXPORT["export_images"]
        with self.assertRaisesRegex(ValueError, "Pisahkan"):
            export(self.dist, report, self.dist / "exports")
        report["checks"]["local_abi"] = False
        with self.assertRaisesRegex(ValueError, "8/8"):
            export(self.dist, report, dest)
        report["checks"]["local_abi"] = True
        stem = "boot-x6871-rama982-7.3.5-20261220-0941"
        prior = dest / (stem + ".img")
        prior.write_bytes(b"old")
        export(self.dist, report, dest)
        self.assertEqual(prior.read_bytes(), b"old")
        other = dest / (stem + "-" + PACK["sha"](self.base)[:8] + ".img")
        self.assertEqual(other.read_bytes(), b"boot")
        self.assertEqual(len(list(dest.iterdir())), 2)
        PACK["verify_checksums"](self.dist)

    def test_profile_target_matches_firmware_dump(self):
        self.assertEqual(self.target["device"], "x6871")
        self.assertEqual(self.target["product"], "Infinix-X6871")
        self.assertEqual(self.target["firmware_target"], "165SP09")
        self.assertEqual(self.target["firmware_build"],
                         "X6871-16.3.0.165SP09(OP007PF001AZ)")
        self.assertEqual(self.target["firmware_op"], "OP007PF001AZ")
        self.assertEqual(self.target["firmware_incremental"], "301650028")
        self.assertEqual(PACK["parse_firmware_build"](self.target["firmware_build"]),
                         {"model": "X6871", "target": "165SP09", "op": "OP007PF001AZ"})

    def test_base_and_kernelsu_packages_accept_target(self):
        self.write_package()
        self.assertEqual(AUDIT["check_package"](self.dist)["firmware_target"], "165SP09")
        self.fields["kernelsu_ramdisk_bytes"] = "1"
        self.ksu.write_bytes(b"boot")
        self.write_package()
        info = AUDIT["check_package"](self.dist)
        self.assertEqual((info["firmware_target"], info["kernelsu_ramdisk_bytes"]),
                         ("165SP09", "1"))

    def test_missing_target_metadata_is_rejected(self):
        for key in PACK["TARGET_KEYS"]:
            with self.subTest(key=key):
                self.fields.pop(key, None)
                self.write_package(note=False)
                with self.assertRaisesRegex(ValueError, "Metadata target paket hilang"):
                    AUDIT["check_package"](self.dist)
                self.fields[key] = self.target[key]

    def test_wrong_device_or_model_is_rejected(self):
        for key, value, message in (
                ("device", "x9999", "Perangkat paket salah"),
                ("product", "Infinix-X9999", "Perangkat paket salah"),
                ("model", "Infinix X9999", "Perangkat paket salah")):
            with self.subTest(key=key):
                self.fields[key] = value
                self.write_package()
                with self.assertRaisesRegex(ValueError, message):
                    AUDIT["check_package"](self.dist)
                self.fields[key] = self.target[key]

    def test_different_firmware_target_is_rejected(self):
        for key, value in (
                ("firmware_target", "155SP20"),
                ("firmware_build", "X6871-16.3.0.155SP20(OP008PF001AZ)"),
                ("firmware_op", "OP008PF001AZ"),
                ("firmware_incremental", "301550057")):
            with self.subTest(key=key):
                self.fields[key] = value
                self.write_package()
                with self.assertRaisesRegex(ValueError, "Target firmware paket berbeda"):
                    AUDIT["check_package"](self.dist)
                self.fields[key] = self.target[key]

    def test_distribution_note_is_required_and_checked(self):
        self.write_package(note=False)
        with self.assertRaisesRegex(ValueError, "Catatan distribusi target"):
            AUDIT["check_package"](self.dist)
        self.write_package()
        (self.dist / PACK["TARGET_NOTE_NAME"]).write_text("target lain\n")
        PACK["write_checksums"](self.dist)
        with self.assertRaisesRegex(ValueError, "Catatan distribusi target"):
            AUDIT["check_package"](self.dist)

    def test_missing_target_rejected_by_default_but_historical_opt_out(self):
        for key in PACK["TARGET_KEYS"]:
            self.fields.pop(key, None)
        self.write_package(note=False)
        with self.assertRaisesRegex(ValueError, "Metadata target paket hilang"):
            AUDIT["check_package"](self.dist)
        self.assertEqual(AUDIT["check_package"](self.dist, require_target=False)["profile"],
                         "M4-experimental")

    def test_inconsistent_profile_is_rejected(self):
        original = PACK["read_config"]()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "firmware.env"
            rows = [f"{key}={value}" for key, value in original.items()]
            path.write_text("\n".join(rows) + "\n")
            self.assertEqual(PACK["read_config"](path), original)
            self.assertEqual(PACK["read_target"](path),
                             {key: original[key] for key in PACK["TARGET_KEYS"]})
            for key, value in (("firmware_target", "155SP20"),
                               ("firmware_op", "OP008PF001AZ"),
                               ("product", "Infinix-X9999")):
                with self.subTest(key=key):
                    changed = [row if not row.startswith(key + "=") else f"{key}={value}"
                               for row in rows]
                    path.write_text("\n".join(changed) + "\n")
                    with self.assertRaisesRegex(ValueError, "tidak konsisten"):
                        PACK["read_target"](path)
            path.write_text("\n".join(rows[:-1]) + "\n")
            with self.assertRaisesRegex(ValueError, "Metadata target profil hilang"):
                PACK["read_target"](path)


if __name__ == "__main__":
    unittest.main()
