#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""DT parsing, module provenance and hardware inventory regressions."""

from pathlib import Path
import runpy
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


if __name__ == "__main__":
    unittest.main()
