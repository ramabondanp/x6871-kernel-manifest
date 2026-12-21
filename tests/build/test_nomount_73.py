#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Regression checks for the NoMount common patch in the 7.3 profile."""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "experiment/7.3"
COMMON = PROFILE / "patches/common-7.3"
PATCH = COMMON / "nomount/nomount.patch"
NOTES = COMMON / "nomount/README.md"
DOC = ROOT / "docs/7.3/NOMOUNT.md"


def added_lines(patch):
    files = {}
    current = None
    for line in patch.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
            files[current] = []
        elif line.startswith("+++ /dev/null"):
            current = None
        elif current and line.startswith("+") and not line.startswith("+++"):
            files[current].append(line[1:])
    return files


class Nomount73Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.files = added_lines(cls.patch)
        cls.c = "\n".join(cls.files["fs/nomount/nomount.c"])
        cls.h = "\n".join(cls.files["fs/nomount/nomount.h"])
        series = (COMMON / "series").read_text(encoding="utf-8").splitlines()
        cls.series = [line.strip() for line in series
                      if line.strip() and not line.startswith("#")]

    def test_series_entry_and_layout(self):
        self.assertIn("nomount/nomount.patch", self.series)
        self.assertEqual(self.series.count("nomount/nomount.patch"), 1)
        self.assertTrue(PATCH.is_file())
        for path in ("fs/nomount/nomount.c", "fs/nomount/nomount.h",
                     "fs/nomount/Kconfig", "fs/nomount/Makefile",
                     "fs/Kconfig", "fs/Makefile",
                     "arch/arm64/configs/gki_defconfig"):
            with self.subTest(path=path):
                self.assertIn(path, self.files)
        self.assertTrue(self.patch.startswith("# SPDX-License-Identifier: GPL-2.0-only\n"))

    def test_build_integration(self):
        self.assertIn('source "fs/nomount/Kconfig"', self.files["fs/Kconfig"])
        self.assertIn("obj-$(CONFIG_NOMOUNT)", "\n".join(self.files["fs/Makefile"]))
        self.assertIn("CONFIG_NOMOUNT=y", self.files["arch/arm64/configs/gki_defconfig"])
        # savedefconfig menempatkan NOMOUNT setelah UNICODE dan mempertahankan
        # baris ini hanya jika default Kconfig bukan y.
        self.assertIn(" CONFIG_UNICODE=y\n+CONFIG_NOMOUNT=y", self.patch)
        kconfig = "\n".join(self.files["fs/nomount/Kconfig"])
        self.assertIn("config NOMOUNT", kconfig)
        self.assertIn("select KEYS", kconfig)
        self.assertIn("default n", kconfig)
        makefile = "\n".join(self.files["fs/nomount/Makefile"])
        self.assertIn("obj-$(CONFIG_NOMOUNT) += nomount.o", makefile)
        self.assertNotIn("-fno-stack-protector", makefile)

    def test_source_policy(self):
        self.assertEqual(self.files["fs/nomount/nomount.c"][0],
                         "// SPDX-License-Identifier: GPL-2.0-only")
        self.assertEqual(self.files["fs/nomount/nomount.h"][0],
                         "/* SPDX-License-Identifier: GPL-2.0-only */")
        self.assertEqual(self.files["fs/nomount/Kconfig"][0],
                         "# SPDX-License-Identifier: GPL-2.0-only")
        self.assertEqual(self.files["fs/nomount/Makefile"][0],
                         "# SPDX-License-Identifier: GPL-2.0-only")
        for name, text in (("nomount.c", self.c), ("nomount.h", self.h)):
            with self.subTest(name=name):
                self.assertIsNone(re.search(r"(?<!BUILD_)BUG(?:_ON)?\(", text))
                self.assertIsNone(re.search(r"\bWARN(?:_ON)?\(", text))

    def test_linux_73_compatibility(self):
        # Android 18 (7.3) exports the VFS helpers without an export namespace.
        gated = self.c.index("#if LINUX_VERSION_CODE >= KERNEL_VERSION(7, 0, 0)")
        imports = self.c.index("MODULE_IMPORT_NS(")
        self.assertLess(gated, imports)
        self.assertIn("#elif LINUX_VERSION_CODE >= KERNEL_VERSION(6, 13, 0)",
                      self.c[gated:imports])
        # Linux 6.19+ hides inode->i_state behind accessors.
        self.assertIn("inode_state_read_once(inode) & I_NEW", self.h)
        self.assertLess(self.h.index("KERNEL_VERSION(6, 19, 0)"),
                        self.h.index("inode_state_read_once"))
        # 7.3 uses the four-argument getattr and mmap_prepare APIs.
        self.assertIn("NM_HAS_GETATTR_REQUEST_MASK", self.c)
        self.assertIn("NM_HAS_GETATTR_REQUEST_MASK", "\n".join(self.files["fs/nomount/Makefile"]))
        self.assertIn("generic_file_mmap_prepare", self.c)
        self.assertIn(".mmap_prepare = generic_file_mmap_prepare", self.c)
        self.assertIn(".iterate_shared = nm_dir_iterate_dir", self.c)
        # NoMount's protocol and key transport must remain unchanged.
        self.assertIn('#define NOMOUNT_BASE_VERSION "24"', self.h)
        self.assertIn('"nomount"', self.c)

    def test_documentation_is_linked(self):
        self.assertTrue(NOTES.is_file())
        self.assertTrue(DOC.is_file())
        self.assertIn("NOMOUNT.md", (ROOT / "docs/README.md").read_text(encoding="utf-8"))
        notes = NOTES.read_text(encoding="utf-8")
        self.assertIn("maxsteeel/nomount", notes)
        self.assertIn("cd1cc93", notes)
        self.assertIn("GPL-2.0-only", notes)


if __name__ == "__main__":
    unittest.main()
