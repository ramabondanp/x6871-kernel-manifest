# SPDX-License-Identifier: GPL-2.0-only
"""Check the Kbuild files generated from small module declarations."""
from pathlib import Path
import runpy
import tempfile
import unittest

PROFILE = Path(__file__).resolve().parents[2] / "profiles/7.3"
KBUILD = runpy.run_path(str(PROFILE / "tools/build/kbuild.py"))
DEVICE = KBUILD["DEVICE"]
LOAD = 'load("//build/bazel_mgk_rules:mgk_ddk_ko.bzl", "define_mgk_ddk_ko")\n'
CORE = """
load("//build/kernel/kleaf:kernel.bzl", "ddk_headers")
load("@mgk_info//:dict.bzl", "SUPPORT_PLATFORM")
ddk_headers(name = "api", hdrs = glob(["include/*.h"]), includes = ["include"],
            linux_includes = ["override"])
define_mgk_ddk_ko(name = "core", srcs = glob(["**/*.c"], exclude = ["off.c", "on.c"]),
    hdrs = [":api"], copts = ["-Wall", "-I$(srctree)/kernel", "-I$(DEVICE_MODULES_PATH)/x"],
    local_defines = ["PLATFORM=" + SUPPORT_PLATFORM],
    conditional_srcs = {"CONFIG_CORE": {True: ["on.c"], False: ["off.c"]}})
"""
USER = """
define_mgk_ddk_ko(name = "user", srcs = ["user.c"], ko_deps = ["//%s/core:core"])
define_mgk_ddk_ko(name = "unused", srcs = ["unused.c"])
""" % DEVICE
SPLIT = """
define_mgk_ddk_ko(name = "core", module_type = "main", ko_deps = [":one", ":two"],
                  linux_includes = ["shared"])
define_mgk_ddk_ko(name = "one", module_type = "sub", srcs = ["one.c"])
define_mgk_ddk_ko(name = "two", module_type = "sub", out = "sub/two.ko", srcs = ["sub/two.c"])
"""


class KbuildTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "lab"
        self.out = Path(temp.name) / "out"
        (self.out / "src").mkdir(parents=True)
        self.write("BUILD.bazel", "")
        self.write("kernel/kleaf/devices/registry.bzl",
                   'DEVICE_MODULES = {"x6871": ["//%s/user:user", "//%s/split:core"]}\n' % (DEVICE, DEVICE))
        self.write("core/BUILD.bazel", LOAD + CORE)
        self.write("user/BUILD.bazel", LOAD + USER)
        self.write("split/BUILD.bazel", LOAD + SPLIT)
        for name in ("core/a.c", "core/deep/b.c", "core/on.c", "core/off.c", "core/include/api.h",
                     "core/nested/skipped.c", "core/nested/BUILD.bazel"):
            self.write(name, "")

    def write(self, name, text):
        path = self.root / DEVICE / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def stage(self, configured=()):
        tree = KBUILD["load_tree"](self.root, "x6871", "mt6895", "")
        KBUILD["stage"](tree, self.out, "x6871", set(configured))

    def test_dependencies_sources_and_conditions(self):
        self.stage()
        self.assertEqual((self.out / "targets").read_text().splitlines(),
                         [f"//{DEVICE}/{name}" for name in ("core:core", "split:core", "user:user")])
        core = (self.out / "rules/core/Kbuild").read_text().splitlines()
        for line in ("obj-m += core.o", "core-y += a.o", "core-y += deep/b.o",
                     "core-$(CONFIG_CORE) += on.o", "CFLAGS_deep/b.o += @$(obj)/core.cflags"):
            self.assertIn(line, core)
        self.assertEqual(core[core.index("ifeq ($(CONFIG_CORE),)"):][:3],
                         ["ifeq ($(CONFIG_CORE),)", "core-y += off.o", "endif"])
        self.assertNotIn("skipped", "\n".join(core))
        flags = (self.out / "obj/core/core.cflags").read_text().splitlines()
        self.assertEqual(flags[0], "-DPLATFORM=mt6895")
        self.assertEqual(flags[-3:], ["-Wall", f"-I{self.root}/common/kernel", f"-I{self.root}/{DEVICE}/x"])
        # A user sees the headers exported by its provider.
        self.assertIn(f"-I{self.root}/{DEVICE}/core/include",
                      (self.out / "obj/user/user.cflags").read_text().splitlines())
        user = (self.out / "rules/user/Kbuild").read_text()
        self.assertIn(f"LINUXINCLUDE := -I{self.root}/{DEVICE}/core/override ", user)
        self.assertNotIn("user-y", user)

    def test_main_module_and_duplicate_name(self):
        self.stage()
        self.assertEqual((self.out / "rules/Kbuild").read_text().splitlines(),
                         ["obj-m += core/", "obj-m += core_split/", "obj-m += core_split/sub/",
                          "obj-m += user/"])
        self.assertIn("obj-m += two.o", (self.out / "rules/core_split/sub/Kbuild").read_text())
        self.assertIn(f"-I{self.root}/{DEVICE}/split/shared",
                      (self.out / "rules/core_split/Kbuild").read_text())
        self.assertEqual((self.out / "src/core_split").resolve(), (self.root / DEVICE / "split").resolve())

    def test_unchanged_rules_keep_time_and_config_is_required(self):
        self.stage()
        rule = self.out / "rules/core/Kbuild"
        before = rule.stat().st_mtime_ns
        self.stage()
        self.assertEqual(rule.stat().st_mtime_ns, before)
        with self.assertRaisesRegex(ValueError, "Konfigurasi modul"):
            self.stage(["user"])
        header = self.out / "cfg/user/include/generated/autoconf.h"
        header.parent.mkdir(parents=True)
        header.touch()
        self.stage(["user"])
        self.assertIn(f"include {self.out}/cfg/user/include/config/auto.conf",
                      (self.out / "rules/user/Kbuild").read_text().splitlines())

    def test_reject_missing_target_and_unknown_source(self):
        self.write("user/BUILD.bazel", LOAD + USER.replace("core:core", "core:gone"))
        with self.assertRaisesRegex(ValueError, "tidak ditemukan"):
            self.stage()
        self.write("user/BUILD.bazel", LOAD + USER.replace('"user.c"', '"user.S"'))
        with self.assertRaisesRegex(ValueError, "Jenis sumber"):
            self.stage()


if __name__ == "__main__":
    unittest.main()
