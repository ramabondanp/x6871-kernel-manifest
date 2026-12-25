# SPDX-License-Identifier: GPL-2.0-only
"""Check M4 inputs, KCFI coverage and the X6871 ABI comparison."""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

M5 = runpy.run_path(str(Path(__file__).resolve().parents[2] / "experiment/7.3/tools/audit/verify-m5.py"))
PACK = M5["pack"]


class PackageChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dist = Path(tmp.name)
        lock = M5["PROFILE"] / "full.lock"
        shutil.copyfile(lock, self.dist / "full.lock")
        pins = dict(row.split("=", 1) for row in lock.read_text().splitlines() if "=" in row)
        self.target = M5["pack"]["read_target"]()
        self.info = self.dist / ".buildinfo"
        self.info.write_text(
            "profile=M4-experimental\n"
            + "".join(f"{key}={value}\n" for key, value in self.target.items()) +
            f"common={M5['PIN']}\n"
            f"kernel_commit={pins['commit']}\nvendor_commit={pins['vendor_commit']}\n"
            "kernel_dirty_files=0\nvendor_dirty_files=0\nboot_bytes=4\n")
        (self.dist / M5["pack"]["TARGET_NOTE_NAME"]).write_text(
            M5["pack"]["target_note"](self.target))
        self.base = self.dist / PACK["BASE_BOOT_NAME"]
        self.ksu = self.dist / PACK["KERNELSU_BOOT_NAME"]
        self.base.write_bytes(b"boot")

    def write_checksums(self, exclude=None):
        rows = [f"{M5['digest'](p)}  {p.name}\n" for p in self.dist.iterdir()
                if p.name != "SHA256SUMS" and p != exclude]
        (self.dist / "SHA256SUMS").write_text("".join(rows))

    def test_relink_receipt_bound_to_package_even_on_repack(self):
        record = self.dist / "relink.json"
        record.write_text('{"format":"m3-relink-v1"}')
        self.info.write_text(self.info.read_text() + "build_flow=m3-relink-v1\n"
                             + f"m3_evidence_sha256={M5['digest'](record)}\n")
        self.write_checksums()
        M5["check_package"](self.dist)
        record.write_text('{"format":"m3-relink-v1","changed":true}')
        self.write_checksums()
        with self.assertRaisesRegex(ValueError, "Bukti M3"):
            PACK["read_package_info"](self.dist)

    def test_base_image_required_even_if_checksum_removed(self):
        self.write_checksums()
        M5["check_package"](self.dist)
        self.base.unlink()
        self.write_checksums()
        with self.assertRaises(ValueError):
            M5["check_package"](self.dist)

    def test_kernelsu_image_required_if_declared(self):
        self.info.write_text(self.info.read_text() + "kernelsu_ramdisk_bytes=1\n")
        self.ksu.write_bytes(b"root")
        self.write_checksums()
        M5["check_package"](self.dist)
        self.ksu.unlink()
        self.write_checksums()
        with self.assertRaises(ValueError):
            M5["check_package"](self.dist)

    def test_unlisted_or_empty_image(self):
        self.write_checksums(exclude=self.base)
        with self.assertRaises(ValueError):
            M5["check_package"](self.dist)
        for data in (b"", b"boo"):
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, "Ukuran"):
                self.base.write_bytes(data)
                self.write_checksums()
                M5["check_package"](self.dist)

    def test_image_must_be_regular_and_listed_once(self):
        self.write_checksums()
        sums = self.dist / "SHA256SUMS"
        sums.write_text(sums.read_text() * 2)
        with self.assertRaisesRegex(ValueError, "SHA256SUMS"):
            M5["check_package"](self.dist)
        self.base.rename(self.dist / "payload")
        self.base.symlink_to("payload")
        self.write_checksums()
        with self.assertRaisesRegex(ValueError, "distribusi M4"):
            M5["check_package"](self.dist)

    def test_undeclared_kernelsu_image(self):
        self.ksu.write_bytes(b"root")
        self.write_checksums()
        with self.assertRaisesRegex(ValueError, "Image boot"):
            M5["check_package"](self.dist)


class LocalAuditShell(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        root = self.root
        profile = root / "experiment/7.3"
        tools = profile / "tools/audit"
        tools.mkdir(parents=True)
        (root / "tools").mkdir()
        for name in ("lab", "work"):
            (root / name).mkdir()
        audit = tools / "audit-m5.sh"
        shutil.copy2(M5["TOOLS"] / "audit/audit-m5.sh", audit)
        (profile / "profile.env").write_text(
            'PROFILE=$(cd "$(dirname "$0")/../.." && pwd)\n'
            'WS="$PWD/ws"\nTREE=device\nverify_full_modules() { :; }\n'
            'clang_tool() { echo "$WS/clang/bin/$1"; }\n'
            'die() { echo "$*" >&2; exit 1; }\n')
        (root / "tools/check-private-structs.py").touch()
        (tools / "verify-m5.py").write_text(
            'import sys\nfrom pathlib import Path\nPath("ran").write_text(" ".join(sys.argv[1:]))\n')
        self.audit = audit

    def run_audit(self, *args):
        return subprocess.run([self.audit, "--local", *args, "lab", "work", "report"], cwd=self.root,
                              env=dict(os.environ, STG="missing-stg", STGDIFF="missing-stgdiff"),
                              capture_output=True, text=True)

    def test_local_without_stg(self):
        (self.root / "tools/scan-cfi-tracepoints.py").write_text('print("OK pair")\n')
        result = self.run_audit()
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.root / "ran").read_text().split()
        self.assertIn("--local", args)
        self.assertNotIn("--with-stg", args)
        self.assertNotIn("--previous-stg", args)

    def test_explicit_stg_requires_tools(self):
        (self.root / "tools/scan-cfi-tracepoints.py").write_text('print("OK pair")\n')
        result = self.run_audit("--with-stg")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing-stg", result.stderr)
        self.assertFalse((self.root / "ran").exists())

    def test_mixed_success_and_skipped_module_stops_audit(self):
        (self.root / "tools/scan-cfi-tracepoints.py").write_text(
            'import sys\nprint("OK pair")\nprint("SKIP broken.ko", file=sys.stderr)\n')
        result = self.run_audit()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SKIP broken.ko", (self.root / "report/cfi.txt").read_text())
        self.assertFalse((self.root / "ran").exists())


class Comparison(unittest.TestCase):
    def setUp(self):
        self.providers = {"present": (1, "vmlinux"), "extra": (2, "vmlinux"), "peer": (3, "provider.ko")}
        self.imports = {"consumer.ko": ({"optional"}, {"present": 1, "extra": 2, "peer": 3, "optional": 4})}

    def compare(self, protected=()):
        return M5["compare"](self.imports, self.providers, protected, {"present": 5}, {"present"})

    def test_local_match_is_not_a_reference_match(self):
        result = self.compare()
        self.assertEqual(result["crc"], {"consumer.ko": {"present": ["0x1", "0x5"]}})

    def test_trim_only_counts_vmlinux_providers(self):
        result = self.compare()
        self.assertEqual(result["non_kmi"], {"consumer.ko": ["extra"]})
        self.assertEqual(result["outside_by_provider"]["provider.ko"]["consumer.ko"], ["peer"])

    def test_protected_exemption_does_not_hide_crc(self):
        result = self.compare({"consumer.ko"})
        self.assertFalse(result["non_kmi"])
        self.assertTrue(result["crc"])

    def test_local_mismatch_stops_review(self):
        self.providers["present"] = (5, "vmlinux")
        with self.assertRaisesRegex(ValueError, "CRC lokal"):
            self.compare()


class BootClosure(unittest.TestCase):
    def test_recovery_cannot_depend_on_normal_boot(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "modules.load").write_text("a.ko\n")
            (path / "modules.load.recovery").write_text("b.ko\n")
            (path / "modules.dep").write_text("a.ko:\nb.ko:\n")
            graph = {"a.ko": set(), "b.ko": set()}
            imports = {"a.ko": (set(), {}), "b.ko": (set(), {"a": 1})}
            providers = {"a": (1, "a.ko")}
            with self.assertRaises(ValueError):
                M5["check_boot"](path, imports, providers, graph)
            graph["b.ko"].add("a.ko")
            (path / "modules.dep").write_text("a.ko:\nb.ko: a.ko\n")
            self.assertEqual(M5["check_boot"](path, imports, providers, graph),
                             {"modules.load": 1, "modules.load.recovery": 2})


class RelinkEvidence(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.lab = Path(folder.name)
        self.reuse = M5["reuse"]
        self.base = self.lab / "gki/cache/last_build/common"
        self.gki = self.lab / "bazel-bin/common/kernel_aarch64"
        self.m1 = self.lab / "gki/m1"
        (self.lab / "single_boot").mkdir()
        (self.lab / "common").mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.lab / "common", check=True)
        (self.base / "certs").mkdir(parents=True)
        (self.base / "include/config").mkdir(parents=True)
        (self.gki / "include/config").mkdir(parents=True)
        self.m1.mkdir()
        config = "".join("CONFIG_" + opt + "=y\n" for opt in (
            "SINGLE_BOOT_LOADER", "BLK_DEV_INITRD", "RD_ZSTD", "PAGE_SIZE_4KB",
            "CFI", "MODULE_SIG", "MODVERSIONS")) + 'CONFIG_INITRAMFS_SOURCE=""\n'
        for path in self.reuse["baseline"](self.lab):
            path.write_text(path.name)
        (self.gki / "kernel_aarch64_dot_config").write_text(config)
        (self.base / ".config").write_text(config)
        (self.base / "include/config/kernel.release").write_text("kernel.release")
        (self.base / "certs/signing_key.x509").write_text("signing_key.x509")
        (self.gki.parent / "kernel_aarch64_env.sh").write_text("clang")
        (self.m1 / "modules-production.txt").write_text("gki.ko\n")
        (self.gki / "gki.ko").write_bytes(b"signed")
        (self.base / "built-in.a").write_bytes(b"archive")
        self.reuse["snapshot"](self.lab)

    def test_tamper_or_alias_rejected(self):
        self.reuse["verify"](self.lab)
        for path in (self.gki / "gki.ko", self.gki / "Module.symvers",
                     self.gki / "vmlinux.symvers", self.base / "built-in.a",
                     self.base / "certs/signing_key.x509", self.base / ".config",
                     self.gki.parent / "kernel_aarch64_env.sh"):
            data = path.read_bytes()
            path.write_bytes(data + b"changed")
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.reuse["verify"](self.lab)
            path.write_bytes(data)
        saved = self.m1 / "baseline/Module.symvers"
        saved.unlink()
        os.link(self.gki / "Module.symvers", saved)
        with self.assertRaisesRegex(ValueError, "Salinan bukti"):
            self.reuse["verify"](self.lab)

    def test_no_mixing_package_and_lab(self):
        with self.assertRaisesRegex(ValueError, "Bukti M3"):
            M5["check_relink"]({}, self.lab, self.lab, self.lab)
        (self.lab / "single_boot").rmdir()
        with self.assertRaisesRegex(ValueError, "Paket pilot"):
            M5["check_relink"]({"build_flow": self.reuse["FORMAT"]}, self.lab, self.lab, self.lab)
