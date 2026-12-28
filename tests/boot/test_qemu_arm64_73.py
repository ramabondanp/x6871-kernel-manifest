# SPDX-License-Identifier: GPL-2.0-only
"""Console and revision checks that do not need a build or QEMU."""
from pathlib import Path
import io
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "profiles/7.3/tests/boot"))
import bisect_arm64
import qemu_arm64
import qemu_modules
import qemu_vm
from qemu_log import KNOWN_WARNINGS, assess, compare, symbolize

PID = "[    1.234567][    T1] X6871 PID1 aarch64 7.3.11\n"
DONE = "X6871 PASS boot\nreboot: Power down\n"
BOOT = PID + DONE
LOAD = "X6871 LOAD /lib/modules/zsmalloc.ko\nX6871 LOAD /lib/modules/zram.ko\n"
OOM = ("X6871 OOM begin pid=64\nvm-oom invoked oom-killer: gfp_mask=0xcc0\n"
       "oom-kill:constraint=CONSTRAINT_MEMCG,oom_memcg=/victim,task_memcg=/victim,"
       "task=vm-oom,pid=64,uid=0\nMemory cgroup out of memory: Killed process 64 (vm-oom) total-vm:1\n"
       "X6871 OOM end pid=64 kills=1\n")
STRESS = (PID + "X6871 ASHMEM readonly=1 private=1\n" + LOAD + "X6871 SWAP pages=8192\nX6871 RECLAIM swap_bytes=12582912 pgscan=3072\n"
          + OOM + LOAD + "X6871 FAULT ENOMEM EIO recovered\nX6871 MODULES cycles=2 busy=2\n"
          "X6871 BINDER sync=16 oneway=16 dead_reply=1\n# input_core: pass:4 fail:0 skip:0 total:4\n"
          "ok 1 input_core\nX6871 PASS stress\nreboot: Power down\n")
WARN = "[    0.100000][   T11] WARNING: fs/debugfs/file.c:1079 at foo+0x8/0xc, CPU#1: x\n"


def read(log, mode="boot", debug=False, strict=False, code=0):
    return assess(log, "7.3.11", mode, debug, strict, code)


class ConsoleTest(unittest.TestCase):
    def test_order_identity_and_truncation(self):
        self.assertEqual(read(BOOT)["result"], "pass")
        for broken in ("", PID, DONE + PID, BOOT + PID, BOOT[:-3],
                       BOOT.replace("7.3.11", "7.3.10"), BOOT.replace("aarch64", "x86_64")):
            with self.subTest(log=broken):
                self.assertEqual(read(broken)["result"], "incomplete")
        self.assertEqual(read(BOOT, code=1)["result"], "qemu-error")
        self.assertEqual(read(BOOT, code=None)["result"], "timeout")

    def test_panic_despite_success_or_timeout(self):
        for code in (0, 1, None):
            self.assertEqual(read(BOOT + "Kernel panic - not syncing: test", code=code)["result"],
                             "panic")
        self.assertEqual(read(BOOT.replace("boot\n", "panic\n"), mode="panic")["result"], "incomplete")

    def test_faults_take_priority(self):
        for msg in ("Oops: 0000", "BUG: KASAN: invalid-access", "CFI failure at x",
                    "BUG: KFENCE: use-after-free", "UBSAN: shift", "KCSAN: data-race",
                    "rcu: INFO: rcu_preempt detected stalls on CPUs/tasks:",
                    "INFO: task x blocked for more than 120 seconds.", "watchdog: BUG: soft lockup",
                    "WARNING: refcount_t: underflow", "psi: inconsistent task state! task=97:kswapd0",
                    "X6871 FAIL errno=1", "not ok 1 input_core"):
            with self.subTest(msg=msg):
                self.assertEqual(read(BOOT + msg)["result"], "failure")

    def test_warn_and_compare(self):
        old = read(WARN + BOOT)
        same = read(WARN.replace("CPU#1", "CPU#0") + BOOT)
        self.assertEqual(old["result"], "warning")
        self.assertEqual(read(WARN + BOOT, strict=True)["result"], "warning")
        self.assertEqual(compare(old, same)["added"], {})
        twice = read(WARN + WARN + BOOT)
        self.assertEqual(compare(old, twice)["added"], {old["warnings"][0]: 1})
        self.assertEqual(compare(old, read(BOOT))["removed"], {old["warnings"][0]: 1})

    def test_gate_counts_each_known_warning(self):
        known = next(iter(KNOWN_WARNINGS)) + "\n"
        self.assertEqual(read(2 * known + BOOT)["result"], "pass")
        self.assertEqual(read(known + BOOT, strict=True)["result"], "warning")
        self.assertEqual(read(3 * known + BOOT)["unexpected_warnings"], {known.strip(): 1})
        self.assertEqual(read(known + WARN + BOOT)["result"], "warning")
        self.assertEqual(read(WARN + BOOT + "Oops: bad")["result"], "failure")

    def test_explicit_reference_must_pass_and_match(self):
        ref = dict(scenario={"mode": "boot"}, runs=[read(BOOT)], repeat=1)
        allowed = qemu_arm64.baseline_warnings(ref, ref["scenario"])
        known = next(iter(KNOWN_WARNINGS)) + "\n"
        self.assertEqual(assess(known + BOOT, "7.3.11", "boot", False, False, 0, allowed)
                         ["result"], "warning")
        with self.assertRaises(ValueError):
            qemu_arm64.baseline_warnings(ref, {"mode": "stress"})
        for runs in ([], [read(BOOT)], [read(BOOT), read(PID)]):
            with self.assertRaises(ValueError):
                qemu_arm64.baseline_warnings(dict(ref, repeat=2, runs=runs), ref["scenario"])

    def test_debug_requires_active_kasan(self):
        self.assertEqual(read("kasan=on\n" + BOOT, debug=True)["result"], "incomplete")
        init = "kasan: KernelAddressSanitizer initialized (hw-tags, mode=sync, vmalloc=on)\n"
        self.assertEqual(read(init + BOOT, debug=True)["result"], "pass")

    def test_sched_workers_migrations_and_order(self):
        first = "X6871 SCHED round=1 workers=6 migrations=192\n"
        second = first.replace("round=1", "round=2")
        done = DONE.replace("boot", "sched", 1)
        log = PID + first + second + done

        def check(text, code=0):
            return assess(text, "7.3.11", "sched", False, False, code, rounds=2)

        self.assertEqual(check(log)["result"], "pass")
        self.assertEqual(check(log)["rounds_completed"], 2)
        for broken in (PID + done, first + PID + second + done, PID + second + first + done,
                       PID + first + first + done, log + second, log.replace("workers=6", "workers=5"),
                       log.replace("192", "191"), PID + first + done + second):
            with self.subTest(log=broken):
                self.assertEqual(check(broken)["result"], "incomplete")
        self.assertEqual(check(PID + first, None)["rounds_completed"], 1)
        self.assertEqual(check(PID + first, None)["result"], "timeout")
        self.assertEqual(check(log + "Kernel panic")["result"], "panic")

    def test_churn_rounds_are_complete_and_scope_the_oom(self):
        def cycle(n, pid):
            return (f"X6871 CHURN round={n} begin\n" + LOAD + OOM.replace("64", str(pid)) + LOAD +
                    "X6871 BINDER sync=16 oneway=16 dead_reply=1\nX6871 LOAD /kunit.ko\n"
                    f"X6871 LOAD /input_test.ko\nok 1 input_core\nX6871 CHURN round={n} crowd=96\n")

        def check(text, code=0):
            return assess(text, "7.3.11", "churn", False, False, code, rounds=2)

        one, two = cycle(1, 64), cycle(2, 176)
        done = DONE.replace("boot", "churn", 1)
        log = PID + one + two + done
        self.assertEqual(check(log)["result"], "pass")
        self.assertEqual(check(log)["rounds_completed"], 2)
        for broken in (PID + one + done, PID + two + one + done, PID + one + one + done, log + one,
                       PID + LOAD + one + two + done, log.replace("crowd=96", "crowd=95"),
                       log.replace("ok 1 input_core\n", "", 1), log.replace("X6871 PASS churn\n", "")):
            with self.subTest(log=broken):
                self.assertEqual(check(broken)["result"], "incomplete")
        for broken in (PID + OOM + one + two + done, PID + one + OOM + two + done,
                       log.replace("process 176", "process 1")):
            with self.subTest(log=broken):
                self.assertEqual(check(broken)["result"], "failure")
        self.assertEqual(check(PID + one + "Kernel panic - x")["rounds_completed"], 1)
        self.assertEqual(check(PID + one + "Kernel panic - x")["result"], "panic")
        self.assertEqual(check(PID + one, None)["result"], "timeout")

    def test_s2idle_requires_each_rtc_wakeup(self):
        done = DONE.replace("boot", "suspend", 1)
        cycle = ("X6871 SUSPEND round=1 armed\nPM: suspend entry (s2idle)\nPM: suspend exit\n"
                 "X6871 RESUME round=1 wake=rtc-pl031 success=1 fail=0\n")
        log = PID + "".join(cycle.replace("round=1", f"round={n}") for n in range(1, 4)) + done
        result = read(log, "suspend")
        self.assertEqual(result["result"], "pass")
        self.assertEqual(result["rounds_completed"], 3)
        for token in ("armed", "s2idle", "PM: suspend exit", "rtc-pl031", "success=1", "fail=0"):
            with self.subTest(token=token):
                self.assertEqual(read(log.replace(token, "other", 1), "suspend")["result"],
                                 "incomplete")
        self.assertEqual(read(log.replace(cycle, cycle * 2), "suspend")["result"], "incomplete")
        self.assertEqual(read(PID + cycle + "PM: suspend entry (s2idle)\n", "suspend",
                              code=None)["rounds_completed"], 1)

    def test_rounds_are_bounded_and_mode_specific(self):
        for mode, rounds in (("sched", "0"), ("sched", "257"), ("stress", "1"), ("boot", "1")):
            argv = ["qemu", "out", "report", "--mode", mode, "--rounds", rounds]
            with self.subTest(argv=argv), patch.object(sys, "argv", argv), \
                    patch.object(sys, "stderr", io.StringIO()), self.assertRaises(SystemExit) as exc:
                qemu_arm64.main()
            self.assertEqual(exc.exception.code, 2)

    def test_rseq_requires_all_cases_in_order_without_skips(self):
        names = ["basic_test", "s", "l", "b", "m", "i"]
        cases = [f"X6871 KSELFTEST {n} begin\nX6871 KSELFTEST {n} status=0\n" for n in names]
        done = DONE.replace("boot", "kselftest", 1)
        log = PID + "".join(cases) + done
        self.assertEqual(read(log, "kselftest")["result"], "pass")
        self.assertEqual(read(log, "kselftest")["kselftests_passed"], names)
        for broken in (PID + done, log.replace(cases[1], ""), log.replace("l status=0", "l status=1024"),
                       log.replace("s begin", "s status=0"), log + cases[0],
                       PID + "".join(reversed(cases)) + done):
            with self.subTest(log=broken):
                self.assertEqual(read(broken, "kselftest")["result"], "incomplete")
        failed = PID + cases[0] + "X6871 KSELFTEST s status=6\nX6871 FAIL status == 0"
        self.assertEqual(read(failed, "kselftest")["result"], "failure")
        self.assertEqual(read(failed, "kselftest")["kselftests_passed"], ["basic_test"])

    @patch("shutil.which", return_value=None)
    def test_missing_cross_compiler_and_mismatched_selftests(self, which):
        with self.assertRaisesRegex(ValueError, "gcc-aarch64-linux-gnu"):
            qemu_arm64.build_kselftests(Path("tmp"), Path("lab"))
        ref = dict(scenario={"mode": "kselftest", "kselftests": {"basic_test": "hash"}},
                   runs=[read(BOOT)], repeat=1)
        with self.assertRaisesRegex(ValueError, "Skenario"):
            qemu_arm64.baseline_warnings(ref, {"mode": "kselftest", "kselftests": {"basic_test": "new"}})

    def test_stress_requires_swap_and_all_kunit_cases(self):
        self.assertEqual(read(STRESS, "stress")["result"], "pass")
        for broken in ("8192", "pass:4", "ok 1 input_core", "X6871 PASS stress"):
            with self.subTest(marker=broken):
                self.assertEqual(read(STRESS.replace(broken, "0"), "stress")["result"], "incomplete")

    def test_kunit_accepts_five_cases_of_linux_74(self):
        five = STRESS.replace("pass:4 fail:0 skip:0 total:4", "pass:5 fail:0 skip:0 total:5")
        self.assertEqual(read(five, "stress")["result"], "pass")
        for counts in ("pass:4 fail:0 skip:1 total:5", "pass:4 fail:1 skip:0 total:5",
                       "pass:3 fail:0 skip:0 total:3"):
            with self.subTest(counts=counts):
                log = STRESS.replace("pass:4 fail:0 skip:0 total:4", counts)
                self.assertEqual(read(log, "stress")["result"], "incomplete")

    def test_require_ipc_and_dead_reply(self):
        self.assertEqual(read(STRESS, "stress")["binder"], dict(sync=16, oneway=16, dead_reply=1))
        for part in ("sync=16", "oneway=16", "dead_reply=1"):
            with self.subTest(part=part):
                self.assertEqual(read(STRESS.replace(part, "missing"), "stress")["result"], "incomplete")
        duplicate = STRESS + "X6871 BINDER sync=16 oneway=16 dead_reply=1\n"
        self.assertEqual(read(duplicate, "stress")["result"], "incomplete")

    def test_require_ashmem_regions(self):
        self.assertTrue(read(STRESS, "stress")["ashmem"])
        for part in ("readonly=1", "private=1"):
            with self.subTest(part=part):
                self.assertEqual(read(STRESS.replace(part, "missing"), "stress")["result"], "incomplete")

    def test_oom_is_scoped_to_the_victim(self):
        self.assertEqual(read(STRESS, "stress")["memory"]["oom_pid"], 64)
        self.assertEqual(read(BOOT + OOM)["result"], "failure")
        for case in (STRESS.replace("process 64", "process 65"),
                     STRESS.replace("/victim", "/other"), STRESS.replace("vm-oom", "init"),
                     STRESS + "Out of memory: Killed process 11 (other)",
                     STRESS.replace("kills=1", "kills=2"), STRESS + OOM):
            self.assertEqual(read(case, "stress")["result"], "failure")

    def test_memory_markers_required(self):
        for part in (OOM, "swap_bytes=12582912", "pgscan=3072", "ENOMEM", "EIO", "busy=2", LOAD):
            with self.subTest(marker=part):
                self.assertEqual(read(STRESS.replace(part, "", 1), "stress")["result"], "incomplete")

    @patch("subprocess.check_output")
    def test_vmlinux_matches_image(self, command):
        command.return_value = "Build ID: abcd"
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "Image"
            image.write_bytes(b"GNU\0\xab\xcd")
            self.assertEqual(qemu_arm64.build_id("elf", image), "abcd")
            image.write_bytes(b"GNU\0\xab\xce")
            with self.assertRaisesRegex(ValueError, "Build ID"):
                qemu_arm64.build_id("elf", image)

    @patch("subprocess.check_output")
    def test_arm64_return_address(self, command):
        command.side_effect = ["10 T foo\n20 t bar\n", "a.c:7\nb.c:9\n"]
        symbolize("Call trace:\nfoo+0x8/0x10 (P)\nbar+0x8/0x10\n", "elf", Path("."))
        self.assertEqual(command.call_args.args[0][-2:], ["0x18", "0x24"])

    @patch("subprocess.check_output")
    def test_unambiguous_frames_only(self, command):
        command.side_effect = ["10 T foo\n20 t bar\n30 t bar\n40 T baz\n", "file.c:7\n"]
        log = WARN + "bar+0x4/0xc\nbaz+0x4/0xc [mod]\n"
        self.assertEqual(symbolize(log, "elf", Path(".")), {"foo+0x8/0xc": "file.c:7"})
        self.assertEqual(command.call_args.args[0][-1], "0x18")


class PackagedModulesTest(unittest.TestCase):
    LISTS = [["a-b.ko", "hw.ko", "single_boot_dlkm.ko"], ["user.ko", "lib.ko"], ["last.ko", "crash-user.ko"]]
    DEPS = {"a-b.ko": ["mid.ko", "base.ko"], "mid.ko": ["base.ko"], "base.ko": [], "hw.ko": [],
            "user.ko": ["hw.ko"], "lib.ko": [], "last.ko": ["user.ko", "hw.ko"], "crash.ko": [],
            "crash-user.ko": ["crash.ko"], "single_boot_dlkm.ko": []}
    PLAN = {"base.ko": 0, "mid.ko": 0, "a-b.ko": 0, "hw.ko": 19, "user.ko": 2, "lib.ko": 0,
            "last.ko": 2, "crash-user.ko": 2}

    def plan(self, **changes):
        return qemu_modules.plan(self.LISTS, dict(self.DEPS, **changes), {"crash.ko": "x"}, {"hw.ko": 19})

    def console(self, plan):
        rows = "".join(f"X6871 MODULE {n} begin\nX6871 MODULE {n} errno={c}\n" for n, c in plan.items())
        return PID + rows + DONE.replace("boot", "modules", 1)

    def check(self, log, code=0):
        return assess(log, "7.3.11", "modules", False, False, code, modules=self.PLAN)

    def test_order_and_failures_follow_the_dependencies(self):
        self.assertEqual(list(self.plan().items()), list(self.PLAN.items()))
        with self.assertRaisesRegex(ValueError, "gone.ko"):
            qemu_modules.plan(self.LISTS, self.DEPS, {}, {"gone.ko": 1})

    def test_every_result_must_match(self):
        log = self.console(self.PLAN)
        self.assertEqual(self.check(log)["result"], "pass")
        self.assertEqual(self.check(log)["packaged_modules"]["loaded"], 4)
        for module, code in (("lib.ko", 22), ("hw.ko", 0), ("user.ko", 0), ("hw.ko", 17)):
            with self.subTest(module=module, code=code):
                result = self.check(self.console(self.PLAN | {module: code}))
                self.assertEqual(result["result"], "incomplete")
                self.assertEqual(result["packaged_modules"]["differs"],
                                 {module: dict(expected=self.PLAN[module], actual=code)})
        missing = {k: v for k, v in self.PLAN.items() if k != "lib.ko"}
        self.assertEqual(self.check(self.console(missing))["result"], "incomplete")

    def test_hang_names_the_module(self):
        log = PID + "X6871 MODULE base.ko begin\n"
        self.assertEqual(self.check(log, None)["result"], "timeout")
        self.assertEqual(self.check(log, None)["packaged_modules"]["last"], "base.ko")

    def test_only_the_first_unsigned_notice_is_expected(self):
        notice = "{}: module verification failed: signature and/or required key missing - tainting kernel\n"
        log = self.console(self.PLAN)
        self.assertEqual(self.check(notice.format("base") + log)["result"], "pass")
        self.assertEqual(self.check(notice.format("kunit") + log)["result"], "failure")
        self.assertEqual(self.check(notice.format("base") * 2 + log)["result"], "failure")
        self.assertEqual(read(notice.format("base") + BOOT)["result"], "failure")


class LoaderTest(unittest.TestCase):
    LISTS = [["one.ko", "single_boot_dlkm.ko"], ["one.ko", "two.ko", "hw.ko", "skip.ko"], ["fw.ko", "user.ko"]]
    DEPS = {"one.ko": [], "two.ko": ["one.ko"], "hw.ko": [], "skip.ko": [], "fw.ko": [],
            "user.ko": ["hw.ko"], "single_boot_dlkm.ko": []}
    MESSAGES = ("X6871 LOAD /lib/modules/single_boot_dlkm.ko\n"
                "single_boot_modload: stage1 hw.ko failed (-19)\n"
                "single_boot_modload: stage1 done: loaded=1 existed=1 failed=1 stashed=2 (9 KiB, 5 ms)\n"
                "X6871 VENDOR mount\n"
                "single_boot_modload: stage2 starting after 4035 ms (/vendor/firmware ready, sb=0x63677270)\n"
                "single_boot_modload: stage2 user.ko failed (-2)\n"
                "single_boot_modload: stage2 done: loaded=1 existed=0 failed=1 (7 ms)\n")

    def setUp(self):
        skipped = {"skip.ko": "x"}
        expected = qemu_modules.plan(self.LISTS, self.DEPS, skipped, {"hw.ko": 19})
        self.plan = qemu_modules.loader_plan(self.LISTS, expected, skipped)

    def check(self, messages):
        log = (PID + "X6871 MODULE one.ko begin\nX6871 MODULE one.ko errno=0\n" + messages +
               DONE.replace("boot", "loader", 1))
        return assess(log, "7.3.11", "loader", False, False, 0, modules=self.plan)

    def test_stages_follow_the_packaged_lists(self):
        self.assertEqual(self.plan, ({"one.ko": 0}, {"one.ko": 17, "two.ko": 0, "hw.ko": 19},
                                     {"fw.ko": 0, "user.ko": 2}))

    def test_counters_failures_and_vendor_order(self):
        self.assertEqual(self.check(self.MESSAGES)["result"], "pass")
        rows = self.MESSAGES.splitlines(keepends=True)
        early = "".join([*rows[:3], rows[4], rows[3], *rows[5:]])
        for broken in ("".join(rows[:-1]), early, self.MESSAGES.replace("user.ko", "fw.ko"),
                       self.MESSAGES.replace("stage1 done: loaded=1", "stage1 done: loaded=0"),
                       self.MESSAGES.replace("stashed=2", "stashed=1"), self.MESSAGES.replace("(-19)", "(-2)"),
                       self.MESSAGES + "single_boot_modload: stage1 timed out after 60000 ms\n"):
            with self.subTest(log=broken):
                self.assertEqual(self.check(broken)["result"], "incomplete")


class MonitorTest(unittest.TestCase):
    """A stand-in for QEMU that speaks QMP. Check when RAM is saved."""

    def run_vm(self, reason, timeout=20):
        fake = """
import json, socket, sys, time
server = socket.socket(socket.AF_UNIX)
server.bind("qmp")
server.listen()
stream = server.accept()[0].makefile("rw")
def say(**message):
    print(json.dumps(message), file=stream, flush=True)
say(QMP={})
for line in stream:
    request = json.loads(line)
    name = request["execute"]
    if name == "dump-guest-memory":
        open(request["arguments"]["protocol"][5:], "wb").write(bytes(65536) + b"ram")
    say(**{"return": {}})
    if name == "qmp_capabilities" and sys.argv[1] != "hang":
        say(event="SHUTDOWN", data={"reason": sys.argv[1]})
    if name == "quit":
        break
"""
        with tempfile.TemporaryDirectory() as tmp, (Path(tmp) / "log").open("wb") as log:
            dump = Path(tmp) / "ram.elf"
            code, saved = qemu_vm.run_vm([sys.executable, "-c", fake, reason], log, timeout,
                                         Path(tmp), dump)
            self.assertEqual(saved, dump.exists())
            self.assertFalse((Path(tmp) / "qmp").exists())
            if saved:
                self.assertEqual(dump.read_bytes(), bytes(65536) + b"ram")
        return code, saved

    def test_ram_is_saved_after_a_reset_or_hang_only(self):
        self.assertEqual(self.run_vm("guest-shutdown"), (0, False))
        self.assertEqual(self.run_vm("guest-reset"), (0, True))
        self.assertEqual(self.run_vm("hang", timeout=2), (None, True))

    def test_early_exit_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp, (Path(tmp) / "log").open("wb") as log, \
                self.assertRaisesRegex(ValueError, "QMP"):
            qemu_vm.run_vm([sys.executable, "-c", "raise SystemExit(3)"], log, 20,
                           Path(tmp), Path(tmp) / "ram.elf")


class BisectTest(unittest.TestCase):
    def test_only_matching_fault_is_bad(self):
        for message, expected in (("", 0), ("Kernel panic - not syncing: specific", 1),
                                  ("Oops: unrelated", 125), ("Kernel panic - other", 125)):
            run = read(BOOT + message)
            report = dict(sources={"common": "pin"}, runs=[run])
            code = int(bool(message))
            self.assertEqual(bisect_arm64.verdict(code, report, "pin", "specific"), expected)
            self.assertEqual(bisect_arm64.verdict(code, report, "stale", "specific"), 128)
        for run in (read(PID), read(PID, code=None), read(PID, code=1)):
            report = dict(sources={"common": "pin"}, runs=[run])
            self.assertEqual(bisect_arm64.verdict(1, report, "pin", "specific"), 125)
