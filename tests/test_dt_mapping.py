#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""DT parsing, module provenance and hardware inventory regressions."""

import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
walk = runpy.run_path(str(TOOLS / "dts-devices.py"))["walk"]


class DtMappingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.root / "base.dts"
        self.base.write_text(r'''
/dts-v1/;
/ {
    compatible = "example,board";
    bus: soc {
        compatible = "simple-bus";
        mminfra-debug@0x1e827000 {
            compatible = "mediatek,mminfra-debug";
        };
        label: camera@10 {
            compatible = "vendor,camera",
                         "vendor,sensor";
            regulator-compatible = "ignored";
            description = "ignore }; // inside strings";
        };
        off: bus@1 {
            child { compatible = "vendor,hidden"; status = "okay"; };
            status = "disabled";
        };
    };
};
''')
        self.overlay = self.root / "overlay.dts"
        self.overlay.write_text(r'''
/ {
    fragment@7 {
        __overlay__ {
            camera@20 { compatible = "vendor,camera\0vendor,other"; };
            flash@63 { compatible = "vendor,flash"; status = "ok"; };
        };
    };
};
''')

    def command(self, *args, **env):
        return subprocess.run(args, text=True, capture_output=True, cwd=self.root,
                              env={"PATH": os.environ["PATH"], "TMPDIR": str(self.root), **env})

    def test_labeled_nodes_do_not_overwrite_parent(self):
        self.assertEqual(walk(self.base), [
            ("/", "example,board", "okay"),
            ("/soc", "simple-bus", "okay"),
            ("/soc/mminfra-debug@0x1e827000", "mediatek,mminfra-debug", "okay"),
            ("/soc/camera@10", "vendor,camera|vendor,sensor", "okay"),
            ("/soc/bus@1/child", "vendor,hidden", "disabled"),
        ])

    def test_incomplete_node_is_not_silently_accepted(self):
        self.base.write_text('/ { camera { compatible = "vendor,camera"; };')
        with self.assertRaisesRegex(ValueError, "belum ditutup"):
            walk(self.base)

    def test_pipeline_keeps_alias_origins_and_markdown_columns(self):
        for version in ("6.18", "7.3"):
            with self.subTest(version=version):
                tree = self.root / f"kernel_device_modules-{version}"
                tree.mkdir()
                (tree / "debug.c").write_text('.compatible = "mediatek,mminfra-debug",\n')
                build = self.root / f"modules {version}"
                stock = self.root / f"modules {version}-stock"
                (build / "kernel").mkdir(parents=True)
                stock.mkdir()
                (build / "kernel/sensor.ko").write_bytes(
                    b"name=sensor\0alias=of:N*T*Cvendor,sensorC*\0alias=of:N*T*Cvendor,camera\0")
                (stock / "flash.ko").write_bytes(b"alias=of:N*T*Cvendor,flash\0")
                result = self.command(
                    "bash", TOOLS / "generate-dt-tables.sh",
                    "--base", self.base, "--overlay", self.overlay, "--tree", tree,
                    "--src-dir", build, "--stock-dir", stock,
                    KERNEL_VER="wrong", BASE_TSV="wrong",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                out = Path(result.stdout.strip())
                full = (out / "all.md").read_text()
                active = (out / "active.md").read_text()
                overlay = (out / "overlay.md").read_text()
                self.assertIn("`/soc/bus@1/child` | `vendor,hidden` | — | tidak ada | `disabled`", full)
                self.assertNotIn("vendor,hidden", active)
                self.assertIn("`debug.c` | built-in", active)
                self.assertNotIn(str(tree), active)
                self.assertIn(r"`vendor,camera\|vendor,sensor` | `sensor` | source |", active)
                self.assertIn(r"`frag@7/camera@20` | `vendor,camera\|vendor,other` | `sensor` | source | ya |", overlay)
                self.assertIn("`flash` | **MISMATCH** | **tidak** |", overlay)

    def test_legacy_layout_requires_explicit_release(self):
        release = "6.18.67-test"
        src = self.root / "twrp-src/lib/modules" / release
        src.mkdir(parents=True)
        (src / "camera.ko").touch()
        (self.root / "nodes").write_text("/camera\tvendor,camera\tokay\n")
        (self.root / "aliases").write_text(f"vendor,camera\tcamera\t{src}\n")
        (self.root / "empty").touch()
        cmd = (sys.executable, "-B", TOOLS / "dt-device-table.py", "nodes", "aliases", "empty", "empty")
        self.assertNotEqual(self.command(*cmd).returncode, 0)
        result = self.command(*cmd, KERNEL_VER=release)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("`camera` | source", result.stdout)

    def test_reject_missing_overlapping_and_unselected_directories(self):
        src = self.root / "modules"
        link = self.root / "stock"
        src.mkdir()
        link.symlink_to(src)
        (self.root / "empty").touch()
        cmd = (sys.executable, "-B", TOOLS / "dt-device-table.py", "empty", "aliases",
               "empty", "empty", "--src-dir", src)
        self.assertNotEqual(self.command(*cmd, "--stock-dir", "missing").returncode, 0)
        self.assertIn("tumpang tindih", self.command(*cmd, "--stock-dir", link).stderr)
        self.assertIn("tidak ada berkas .ko", self.command(*cmd).stderr)
        (src / "camera.ko").touch()
        (self.root / "aliases").write_text(f"vendor,camera\tcamera\t{src}-old\n")
        self.assertIn("di luar pilihan", self.command(*cmd).stderr)


if __name__ == "__main__":
    unittest.main()
