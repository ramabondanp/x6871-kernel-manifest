# SPDX-License-Identifier: GPL-2.0-only
"""Check that display faults and kernel failures in a boot log are reported."""
import contextlib
import io
from pathlib import Path
import runpy
import unittest

TOOL = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tools/check-boot-log.py"))


class BootLog(unittest.TestCase):
    def check(self, *messages, start="0.000000"):
        text = f"[    {start}] Booting Linux\n"
        text += "".join(f"[   12.141144] {line}\n" for line in messages)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = TOOL["report"](text)
        return code, output.getvalue()

    def test_failures_are_reported(self):
        for name, line in (
            ("layar", "[DISP][E][IRQ] OVL1_2L: frame underflow! 0 reqs are smi hang, cnt=1160"),
            ("layar", "[DISP][E][IRQ] RDMA0: abnormal! cnt=1160"),
            ("layar", "[DISP][E][IRQ] WDMA0: frame underrun!"),
            ("layar", "[DISP][E][IRQ] DSI0: buffer underrun"),
            ("AAL", "[disp_aal][ERR]disp_aal_single_pipe_hist_update:break comp 38 status 0x0"),
            ("CFI", "CFI failure at foo+0x10/0x20 (target: bar+0x0/0x8; expected type: 0x1)"),
            ("panic", "Kernel panic - not syncing: Oops: Fatal exception"),
            ("panic", "Unable to handle kernel paging request at virtual address 0"),
            ("macet", "watchdog: BUG: soft lockup - CPU#3 stuck for 22s!"),
            ("macet", "INFO: task init:1 blocked for more than 120 seconds."),
            ("peringatan", "WARNING: CPU: 1 PID: 2 at mm/slub.c:1 foo+0x0/0x4"),
            ("peringatan", "WARNING: mm/slub.c:1 at foo+0x0/0x4, CPU#1: init/1"),
        ):
            with self.subTest(line=line):
                code, output = self.check(line)
                self.assertEqual(code, 1)
                self.assertIn(name, output)

    def test_similar_healthy_lines_are_ignored(self):
        code, output = self.check(
            "init: SysPropSet: persist.vendor.aeev.fatal.underrun.dbnumber to 0",
            "[DISP]mtk_output_dsi_disable, underrun force release:1",
            "[DISP]enable underrun irq after force_high_step set to 0",
            "[VGO][ERROR] videogo_ioctl:689 kfifo_out is abnormal: 0",
            "Trustonic TEE: 501(5)|WARNING: insecure default Trustonic key detected",
            "WARNING: Unprivileged eBPF is enabled, data leaks possible",
        )
        self.assertEqual(code, 0, output)

    def test_aborted_suspend_is_only_a_note(self):
        code, output = self.check(
            "PM: suspend entry (s2idle)",
            "PM: Some devices failed to suspend, or early wake event detected")
        self.assertEqual(code, 0)
        self.assertIn("suspend batal: 1 kali", output)

    def test_missing_early_boot_is_visible(self):
        self.assertIn("tidak tercakup", self.check(start="8.459468")[1])
        self.assertNotIn("tidak tercakup", self.check()[1])

    def test_log_without_timestamps_is_rejected(self):
        for text in ("", "dmesg: read kernel buffer failed\n"):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(TOOL["report"](text), 2)


if __name__ == "__main__":
    unittest.main()
