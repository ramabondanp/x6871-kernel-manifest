#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise Single Boot preflight and reuse with synthetic build tools."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LTS_PIN = "3a182c7628ca5d85d08438b5772e0033a5a6b35a"
REL = "6.18.67-android17-6-fixture-rama982-4k"
SYM = "0x00000001\tfixture_symbol\tvmlinux\tEXPORT_SYMBOL\n"


class SingleBootCacheTest(unittest.TestCase):
    def put(self, path, data, executable=False):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data)
        if executable:
            path.chmod(0o755)
        return path

    def git(self, repo, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.root / repo), *args], env=self.env, text=True,
            stderr=subprocess.PIPE,
        )

    def init_repo(self, name):
        (self.root / name).mkdir(parents=True, exist_ok=True)
        self.git(name, "init", "-q")
        self.commit(name, "fixture")
        return self.git(name, "rev-parse", "HEAD").strip()

    def commit(self, name, msg):
        self.git(name, "add", ".")
        self.git(name, "commit", "-qm", msg, "--allow-empty")

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.env = dict(os.environ, TMPDIR=str(self.root / "tmp"),
                        GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="fixture@example.invalid",
                        GIT_COMMITTER_EMAIL="fixture@example.invalid",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        FIXTURE_MAKE_LOG=str(self.root / "make.log"),
                        PATH=str(self.root / "bin") + os.pathsep + os.environ["PATH"])
        self.env.pop("LOCALVERSION_SUFFIX", None)
        self.put("ws/common/Makefile", "VERSION = 6\nPATCHLEVEL = 18\nSUBLEVEL = 67\n")
        self.put("ws/common/scripts/config", "#!/bin/sh\nexit 0\n", True)
        self.patch_paths = {
            "common-6.18-selinux-firmware-load-compat.patch": "security/policy.c",
            "common-6.18-single-boot-initramfs-last.patch": "init/fixture.c",
            "common-6.18-single-boot-modload.patch": "kernel/module/fixture.c",
        }
        for p in self.patch_paths.values():
            self.put("ws/common/" + p, "baseline\n")
        pin = self.init_repo("ws/common")
        for patch, p in self.patch_paths.items():
            self.put("ws/common/" + p, "patched\n")
            diff = self.git("ws/common", "diff", "--", p)
            if "firmware" not in patch:
                diff += (
                    "diff --git a/" + p + ".new b/" + p + ".new\n"
                    "new file mode 100644\n--- /dev/null\n+++ b/" + p + ".new\n"
                    "@@ -0,0 +1 @@\n+new file\n"
                )
            self.put("manifest/patches/" + patch, diff)
            self.git("ws/common", "restore", "--", p)
        for p in ("local_manifest-6.18-lts.xml", "setup.sh"):
            self.put("manifest/" + p, (ROOT / p).read_text().replace(LTS_PIN, pin))
        (self.root / "manifest/tools").mkdir(parents=True)
        shutil.copy2(ROOT / "tools/build-single-boot.sh",
                     self.root / "manifest/tools/build-single-boot.sh")
        for p in ("tools/single-boot/Makefile", "tools/single-boot/single_boot_dlkm.c",
                  "devices/x6871/device.env"):
            self.put("manifest/" + p, (ROOT / p).read_text())
        self.dm = "ws/kernel_device_modules-6.18"
        self.vm = "ws/vendor/mediatek/kernel_modules"
        self.init_repo(self.dm)
        self.init_repo(self.vm)

    def run_boot(self, *args):
        return subprocess.run(
            ["bash", str(self.root / "manifest/tools/build-single-boot.sh"),
             "--ws", str(self.root / "ws"), "--out-dir", str(self.root / "ws/bazel"),
             "--work-dir", str(self.root / "work"), "--out", str(self.root / "out/boot.img"),
             *args],
            env=self.env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=15,
        )

    def setup_tools(self):
        kbin = "ws/bazel/cache/execroot/_main/bazel-out/k8-fastbuild/bin"
        hermetic = kbin.replace("k8-fastbuild", "k8-opt-exec-fixture")
        hermetic += "/build/kernel/hermetic-tools"
        self.put(kbin + "/common/kernel_aarch64_env.sh",
                 "TOOL_ARGS=''\nkleaf_internal_eval_ldflags() { :; }\n"
                 "kleaf_internal_eval_rust_flags() { :; }\n")
        cfg = kbin + "/common/kernel_aarch64_config/out_dir"
        self.put(cfg + "/.config", "CONFIG_SINGLE_BOOT_LOADER=y\n")
        self.put(cfg + "/localversion", "-fixture-rama982\n")
        kdir = kbin + "/common/kernel_aarch64"
        self.put(kdir + "/vmlinux.symvers", SYM)
        self.put(kdir + "/certs/signing_key.pem", "fixture key\n")
        self.put(kdir + "/certs/signing_key.x509", "fixture certificate\n")
        self.put(cfg + "/abi_symbollist.raw", "fixture_symbol\n")
        self.put(cfg + "/protected_module_names_list", "\n")
        oot_target = "/kernel_device_modules-6.18/mgk_64_k618_customer_modules_install.user"
        self.put(kbin + oot_target + "/staging/lib/modules/" + REL + "/fixture.ko", "source OOT\n")
        self.put(kbin + "/common/kernel_aarch64_modules_install/staging/lib/modules/"
                 + REL + "/gki.ko", "source GKI\n")
        self.put(kbin + "/common/kernel_aarch64_system_dlkm_image/"
                 "system_dlkm.flatten.modules.load", "gki.ko\n")
        self.put(hermetic + "/make", """#!/usr/bin/env python3
import os
from pathlib import Path
import sys
args = sys.argv[1:]
with open(os.environ['FIXTURE_MAKE_LOG'], 'a') as log:
    log.write('make invoked\\n')
out = Path(next(a[2:] for a in args if a.startswith('O=')))
if dest := next((a[2:] for a in args if a.startswith('M=')), None):
    (Path(dest) / 'single_boot_dlkm.ko').write_text('fixture trigger')
(out / 'Module.symvers').write_text(%r)
(out / 'System.map').write_text('')
(out / 'include/config').mkdir(parents=True, exist_ok=True)
(out / 'include/config/kernel.release').write_text(%r)
if 'Image.lz4' in args:
    boot = out / 'arch/arm64/boot'
    boot.mkdir(parents=True, exist_ok=True)
    (boot / 'Image').write_text('raw fixture image')
    (boot / 'Image.lz4').write_text('compressed fixture image')
""" % (SYM, REL + "\n"), True)
        self.put("bin/zstd", '#!/bin/sh\nwhile [ "$1" != -o ]; do shift; done\nprintf cpio > "$2"\n', True)
        self.put("manifest/tools/single-boot/stage-single-boot.py", r"""
from pathlib import Path
import sys
d = Path(sys.argv[sys.argv.index('--work-dir') + 1]) / 'rd/lib/modules'
d.mkdir(parents=True, exist_ok=True)
for name in ('fixture.ko', 'single_boot_batch.load', 'single_boot_post_vendor.load'):
    (d / name).write_text('fixture\n')
Path(sys.argv[sys.argv.index('--out-cpio') + 1]).write_text('cpio')
""")
        pbin = "ws/prebuilts/kernel-build-tools/linux_musl-x86/bin"
        self.put(pbin + "/avbtool", "#!/bin/sh\nexit 0\n", True)
        self.put(pbin + "/mkbootimg", r"""#!/usr/bin/env python3
from pathlib import Path
import sys
a = sys.argv
size = Path(a[a.index('--ramdisk') + 1]).stat().st_size if '--ramdisk' in a else 0
Path(a[a.index('-o') + 1]).write_text(f'boot image header version: 4\nramdisk size: {size}\n')
""", True)
        self.put(pbin + "/unpack_bootimg", '#!/bin/sh\ncat "$2"\n', True)

    def assert_boot_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue((self.root / "out/boot.img").is_file())

    def test_wrong_common_rejected_before_worktree_creation(self):
        self.commit("ws/common", "not the supported common tree")
        r = self.run_boot()
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertRegex(r.stdout.lower(), r"lts|pin")
        self.assertFalse((self.root / "work").exists())

    def test_exact_firmware_compat_child_is_supported(self):
        self.setup_tools()
        patch = self.root / "manifest/patches/common-6.18-selinux-firmware-load-compat.patch"
        self.git("ws/common", "apply", str(patch))
        self.commit("ws/common", "apply fixture firmware compatibility patch")
        self.assert_boot_ok(self.run_boot())

    def test_repack_requires_receipt_before_touching_cache(self):
        self.setup_tools()
        self.put("work/common-src/keep-me", "unrelated data\n")
        r = self.run_boot("--repack-only")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertRegex(r.stdout.lower(), r"repack|cache|relink")
        self.assertEqual((self.root / "work/common-src/keep-me").read_text(),
                         "unrelated data\n")
        self.assertFalse((self.root / "out/boot.img").exists())

    def test_full_run_preserves_foreign_worktree(self):
        self.setup_tools()
        marker = self.put("work/common-src/keep-me", "unrelated data\n")
        r = self.run_boot()
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertEqual(marker.read_text(), "unrelated data\n")
        self.assertFalse((self.root / "out/boot.img").exists())

    def test_reuse_checks_unpatched_files_without_writing_index(self):
        self.setup_tools()
        self.assert_boot_ok(self.run_boot())
        worktree = "work/common-src"
        index = Path(self.git(worktree, "rev-parse", "--path-format=absolute",
                              "--git-path", "index").strip())
        original_index = index.read_bytes()
        self.assert_boot_ok(self.run_boot("--repack-only"))
        self.assertEqual(index.read_bytes(), original_index)
        script = self.root / worktree / "scripts/config"
        original_source = script.read_text()
        for flag in (None, "--assume-unchanged", "--skip-worktree"):
            with self.subTest(flag=flag):
                if flag:
                    self.git(worktree, "update-index", flag, "scripts/config")
                script.write_text(original_source.replace("exit 0", "exit 1"))
                r = self.run_boot("--repack-only")
                self.assertNotEqual(r.returncode, 0, r.stdout)
                self.assertIn("modified common-src", r.stdout)
                script.write_text(original_source)
                if flag:
                    self.git(worktree, "update-index", "--no-" + flag[2:], "scripts/config")
        self.git(worktree, "update-index", "--split-index")
        self.assert_boot_ok(self.run_boot("--repack-only"))
        script.write_text(original_source.replace("exit 0", "exit 1"))
        r = self.run_boot("--repack-only")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("modified common-src", r.stdout)

    def test_relink_receipt_protects_image_stage_and_source(self):
        self.setup_tools()
        r = self.run_boot()
        self.assert_boot_ok(r)
        make_log = (self.root / "make.log").read_bytes()
        ramdisk = self.put("ksu.lz4", "alternate ramdisk")
        r = self.run_boot("--repack-only", "--kernelsu-ramdisk", str(ramdisk))
        self.assert_boot_ok(r)
        self.assertTrue((self.root / "out/boot-kernelsu.img").is_file())
        self.assertEqual((self.root / "make.log").read_bytes(), make_log)
        info_before = (self.root / "out/boot.img.buildinfo").read_bytes()
        self.assertIn(self.git(self.dm, "rev-parse", "HEAD").strip().encode(), info_before)
        lists = self.root / "work/stage/rd/lib/modules"
        image = self.root / "work/out_single/arch/arm64/boot/Image.lz4"
        r = self.run_boot("--repack-only", "--clean")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertTrue(image.is_file())
        worktree_file = self.root / "work/common-src/init/fixture.c"
        original = worktree_file.read_text()
        worktree_file.write_text(original + "local edit\n")
        r = self.run_boot("--repack-only")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertTrue(worktree_file.read_text().endswith("local edit\n"))
        worktree_file.write_text(original)
        for path in (image, lists / "fixture.ko", lists / "single_boot_batch.load"):
            with self.subTest(path=path.name):
                original = path.read_bytes()
                path.write_bytes(b"modified artifact")
                r = self.run_boot("--repack-only")
                self.assertNotEqual(r.returncode, 0, r.stdout)
                path.write_bytes(original)
        self.commit(self.dm, "source advanced")
        r = self.run_boot("--repack-only")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertEqual((self.root / "out/boot.img.buildinfo").read_bytes(), info_before)


if __name__ == "__main__":
    unittest.main()
