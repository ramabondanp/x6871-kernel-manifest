# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the full M3 scheduler with local Git trees and a recording make."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

PROFILE = Path(__file__).resolve().parents[2] / "experiment/7.3"
DEVICE = "kernel_device_modules-7.3"
VENDOR = "vendor/mediatek/kernel_modules"
CONFIG = """CONFIG_MTK_TASK_TURBO=m
CONFIG_MTK_VIP_ENGINE=m
# CONFIG_PINCTRL_MT6858 is not set
CONFIG_PINCTRL_MT6895=m
"""
SETUP = r"""
export OUT_DIR="$M2/common"
export MAKEFLAGS="${MAKEFLAGS:-} -j99"
make() {
    if [[ ${!#} == prepare ]]; then
        echo "$action" >> "$LAB/prepared"
        [[ $FAIL != prepare ]] || return 44
        return 0
    fi
    if [[ $jobs == shared ]]; then
        [[ $5 == -k && $MAKEFLAGS != *-j99* ]] || return 94
        echo "$action shared" >> "$LAB/steps"
    else
        echo "$action $5" >> "$LAB/steps"
    fi
    case "$action" in
        objects|in-tree)
            touch "$LAB/$action.started"
            if (( JOBS > 1 )) && [[ ${M3_SCHED:-shared} != serial ]]; then
                for i in {1..200}; do
                    [[ -e $LAB/objects.started && -e $LAB/in-tree.started ]] && break
                    sleep 0.01
                done
                [[ -e $LAB/objects.started && -e $LAB/in-tree.started ]] || return 90
            fi
            if [[ -f $LAB/jobs.mk ]]; then
                command make -f "$LAB/jobs.mk" STAGE="$action" || return 95
            fi
            [[ $action != "$FAIL" ]] || return 42
            if [[ $action == objects ]]; then
                echo example.o > "$M2/obj/modules.order"
            else
                echo in-tree > "$OUT_DIR/modules-only.symvers"
            fi
            touch "$LAB/$action.done"
            ;;
        link|runtime)
            [[ -e $LAB/objects.done && -e $LAB/in-tree.done ]] || return 91
            [[ $action != "$FAIL" ]] || return 43
            ;;
    esac
}
"""


def write(path, data=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data)


class ModuleBuild(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.ws, self.lab = root / "ws", root / "lab"
        self.profile = root / "experiment/7.3"
        self.env = {"PATH": os.environ["PATH"], "HOME": str(root)}
        shutil.copytree(PROFILE, self.profile)
        write(root / "devices/x6871/device.env", "DEVICE=x6871\nPLATFORM=mt6895\nOVERLAYS=x\n")
        for path in (".repo/manifests", "external", "build", "prebuilts"):
            (self.ws / path).mkdir(parents=True)
        write(self.ws / "MODULE.bazel")
        write(self.ws / "tools/bazel", "#!/bin/bash\nexit 99\n")
        (self.ws / "tools/bazel").chmod(0o700)
        (root / "tmp").mkdir()
        common = self.lab / "common"

        def git(*args):
            return subprocess.check_output(
                ["git", "-C", common, *args], env=self.env, text=True).strip()

        common.mkdir(parents=True)
        git("init", "-q")
        write(common / "bazel/constants.scl", 'CLANG_VERSION="r1"\n')
        clang = self.ws / "prebuilts/clang/host/linux-x86/clang-r1/bin/clang"
        write(clang)
        clang.chmod(0o700)
        git("add", "bazel")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "constants")
        commit, tree = git("rev-parse", "HEAD"), git("rev-parse", "HEAD^{tree}")
        (self.ws / "common").symlink_to(common)
        for name in (DEVICE, VENDOR):
            shutil.copytree(common, self.lab / name)
            (self.ws / name).parent.mkdir(parents=True, exist_ok=True)
            (self.ws / name).symlink_to(self.lab / name)
        pins = "".join(f"{p}commit={commit}\n{p}tree={tree}\n" for p in ("", "vendor_"))
        for folder in (self.lab, self.profile):
            write(folder / "full.lock", pins)
        write(self.lab / "manifest.xml", "".join(
            f'<project path="{name}" revision="{commit}"/>\n' for name in (DEVICE, VENDOR)))
        write(self.lab / "revisions")
        manifest = self.profile / "local_manifest-7.3.xml"
        xml = ET.parse(manifest)
        xml.find("project[@path='common']").set("revision", commit)
        xml.write(manifest)
        digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
        write(self.lab / "SHA256SUMS", f"{digest}  {manifest.name}\n")
        tools = self.profile / "tools/build"
        write(tools / "verify-manifest.py",
              f'import sys\nprint("{commit}" if "--common-pin" in sys.argv else "preflight")\n')
        write(tools / "objects.py", 'import sys\nprint("objects.py", sys.argv[1])\n')
        write(tools / "verify-full.py", 'print("audit")\n')
        gki = self.lab / "bazel-bin/common/kernel_aarch64"
        write(gki / "include/config/kernel.release", "test\n")
        for name in ("vmlinux", "vmlinux.symvers", "Module.symvers"):
            write(gki / name, "gki\n")
        out = self.lab / "out_bazel_7.3"
        (out / "mgk/ws/bazel-ws").mkdir(parents=True)
        config = out / "mgk/ws/bazel-bin" / DEVICE / "mgk_64_k73.user_config"
        write(config / "out_dir/.config", CONFIG)
        write(config / "mgk_64_k73.user_config_setup.sh", SETUP)
        self.m2 = out / "m2"
        (self.m2 / "obj").mkdir(parents=True)
        for folder in (self.m2, out / "in-tree"):
            scripts = folder / "common/scripts/mod/modpost"
            write(scripts)
            scripts.chmod(0o700)
            write(folder / "common/.config", CONFIG)
            write(folder / "common/include/generated/utsrelease.h", '#define UTS_RELEASE "test"\n')

    def build(self, jobs, fail="", action="modules"):
        return subprocess.run([self.profile / "tools/build/build-full.sh", self.lab, action],
                              env=dict(self.env, JOBS=str(jobs), FAIL=fail), cwd=self.ws,
                              capture_output=True, text=True, timeout=15)

    def steps(self):
        return (self.lab / "steps").read_text().splitlines()

    def test_parallel_budget_and_separate_audit(self):
        self.env["M3_SCHED"] = "split"
        result = self.build(5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertCountEqual(self.steps()[:2], ["objects -j3", "in-tree -j2"])
        self.assertEqual(self.steps()[2:], ["link -j5", "runtime -j5"])
        self.assertEqual(result.stdout.count("preflight"), 1)
        self.assertIn("objects.py verify", result.stdout)
        for step in ("objects", "in-tree", "link", "runtime"):
            self.assertRegex(result.stderr, rf"\[time\] M3\.{step} \d+s rc=0")
        audit = self.build(5, action="audit")
        self.assertEqual(audit.returncode, 0, audit.stderr)
        self.assertIn("preflight", audit.stdout)
        self.assertIn("audit", audit.stdout)

    def test_shared_jobserver(self):
        # The shorter in-tree branch returns its slot to the objects branch.
        # Make starts an additional job only after a slot becomes available.
        write(self.lab / "jobs.mk", r"""
all: $(if $(filter objects,$(STAGE)),a b c d,e)
a b c d e:
	@echo start $@ >> "$$LAB/events"; sleep 0.10; echo end $@ >> "$$LAB/events"
""")
        for jobs in (2, 3, 4):
            with self.subTest(jobs=jobs):
                write(self.lab / "events")
                result = self.build(jobs)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("jobserver unavailable", result.stderr)
                self.assertNotIn("resetting jobserver", result.stderr)
                running = peak = 0
                for event in (self.lab / "events").read_text().splitlines():
                    running += 1 if event.startswith("start") else -1
                    peak = max(peak, running)
                self.assertEqual((peak, running), (jobs, 0))
                self.assertCountEqual(self.steps()[-4:-2], ["objects shared", "in-tree shared"])
                self.assertEqual(self.steps()[-2:], [f"link -j{jobs}", f"runtime -j{jobs}"])

    def test_refresh_modpost_before_cached_external_objects(self):
        result = self.build(1, fail="prepare")
        self.assertEqual(result.returncode, 44, result.stderr)
        self.assertFalse((self.lab / "steps").exists())
        self.assertEqual((self.lab / "prepared").read_text(), "objects\n")

    def test_serial_uses_whole_budget(self):
        self.env["M3_SCHED"] = "serial"
        result = self.build(2)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.steps(), ["objects -j2", "in-tree -j2", "link -j2", "runtime -j2"])

    def test_one_job_is_serial(self):
        result = self.build(1)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.steps(), ["objects -j1", "in-tree -j1", "link -j1", "runtime -j1"])

    def test_failed_producer_stops_link(self):
        for failed, other in (("objects", "in-tree"), ("in-tree", "objects")):
            with self.subTest(stage=failed):
                result = self.build(2, fail=failed)
                self.assertEqual(result.returncode, 42, result.stderr)
                self.assertTrue((self.lab / f"{other}.done").exists())
                self.assertCountEqual(self.steps(), ["objects shared", "in-tree shared"])
                (self.lab / "steps").unlink()

    def test_no_runtime_after_failed_link(self):
        result = self.build(4, fail="link")
        self.assertEqual(result.returncode, 43, result.stderr)
        self.assertEqual(self.steps()[2:], ["link -j4"])

    def test_dirty_sources_stop_before_make(self):
        write(self.lab / DEVICE / "unexpected.c")
        result = self.build(4)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Sumber modul berubah", result.stderr)
        self.assertFalse((self.lab / "steps").exists())

    def save_cache(self):
        for function, filename in (("mgk_base_inputs", "mgk-base"), ("mgk_inputs", "mgk-inputs")):
            data = subprocess.check_output(
                ["bash", "-euc", 'source "$1"; "$2" "$3"', "test",
                 self.profile / "profile.env", function, self.lab], cwd=self.ws, env=self.env)
            write(self.m2 / f"{filename}.sha256", hashlib.sha256(data).hexdigest() + "  -\n")

    def test_kernelsu_incremental_pipeline(self):
        self.save_cache()
        tools = self.profile / "tools"
        write(tools / "single-boot/build-single-boot.sh", '#!/bin/bash\necho "M4 $*"\n')
        write(tools / "audit/audit-m5.sh", '#!/bin/bash\necho "M5 $*"\n')
        command = [self.profile / "build-kernelsu.sh", "--incremental", "--development",
                   self.lab, "../work", "../report"]
        for fail in ("runtime", ""):
            result = subprocess.run(command, cwd=self.ws, env=dict(self.env, JOBS="4", FAIL=fail),
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 43 if fail else 0, result.stderr)
            self.assertEqual(result.stdout.count("preflight"), 1)
            self.assertIn("[time] M3.modules", result.stderr)
            if fail:
                self.assertNotIn("M4 ", result.stdout)
                self.assertNotIn("M5 ", result.stdout)
        self.assertIn("M4 --experimental --with-kernelsu --incremental", result.stdout)
        self.assertIn("M5 --local", result.stdout)

    def test_staged_common_rejected(self):
        write(self.lab / "common/extra", "local")
        subprocess.run(["git", "add", "extra"], cwd=self.lab / "common", check=True)
        result = self.build(2)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Sumber common berubah", result.stderr)

    def test_refresh_checks_inputs(self):
        self.save_cache()

        def refresh():
            return subprocess.run([self.profile / "tools/build/refresh-full-modules.sh", self.lab],
                                  cwd=self.ws, env=self.env, capture_output=True, text=True)

        result = refresh()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("Graf modul berubah", result.stdout)
        write(self.profile / "tools/build/full-stamp.sh", "# changed\n")
        result = refresh()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Konfigurasi atau patch MGK berubah", result.stderr)
