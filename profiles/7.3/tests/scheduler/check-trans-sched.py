#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Test the scheduler on the host and optionally compare it with stock ARM64 code."""
import argparse
import ctypes
import hashlib
import itertools
from pathlib import Path
import random
import struct
import subprocess
import tempfile

# Only these two objects have matching task/record layouts and audited blocks.
STOCK = {
    "c0b3d4ef10d103d8c3cc2f0b159852909cd3a3e0cd2f5f800fd7824cadb8919e": "165SP09",
    "f495c9c6f3dfd97589a4a5b9fd599f65773ee4945e1013854a2cda68f494e468": "155SP20",
}
TASK = 0x3000000
OTHER = TASK + 0x3000
RESULT = TASK + 0x6000
RQ = TASK + 0x7000
STOP = TASK + 0x9000
STACK = TASK + 0xf000


class Reference:
    def __init__(self, elf):
        from elftools.elf.elffile import ELFFile
        from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM

        self.cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        self.cpu.ctl_exits_enabled(True)
        self.cpu.mem_map(TASK, 65536)
        with elf.open("rb") as f:
            image = ELFFile(f)
            for seg in image.iter_segments():
                if seg["p_type"] == "PT_LOAD":
                    addr = seg["p_vaddr"]
                    size = (addr % 4096 + seg["p_memsz"] + 4095) & ~4095
                    self.cpu.mem_map(addr & ~4095, size)
                    self.cpu.mem_write(addr, seg.data())
            self.syms = {s.name: s["st_value"]
                         for s in image.get_section_by_name(".symtab").iter_symbols()}
        self.count = 0

    def put(self, addr, value, size=4):
        self.cpu.mem_write(addr, value.to_bytes(size, "little"))

    def get(self, addr):
        return int.from_bytes(self.cpu.mem_read(addr, 4), "little")

    def run(self, name, regs, start=0, ends=()):
        from unicorn import arm64_const as arm

        base = self.syms[name]
        stops = [base + i for i in ends] or [STOP]
        u = self.cpu
        u.ctl_set_exits(stops)
        u.reg_write(arm.UC_ARM64_REG_SP, STACK)
        u.reg_write(arm.UC_ARM64_REG_LR, STOP)
        for reg, value in regs.items():
            u.reg_write(getattr(arm, 'UC_ARM64_REG_X' + str(reg)), value)
        u.emu_start(base + start, STOP, count=500)
        pc = u.reg_read(arm.UC_ARM64_REG_PC)
        if pc not in stops:
            raise RuntimeError(f"{name} did not finish, pc={pc:#x}")
        if ends:
            return pc - base
        return u.reg_read(arm.UC_ARM64_REG_X0)

    def check(self, actual, expected, context):
        if actual != expected:
            raise ValueError(f"{context}: port={actual}, stock={expected}")
        self.count += 1

    def task(self, p, tags, prio=120, leader=True, exiting=False, record=True, runtime=0):
        self.put(p + 0xd28, p + 0x2000 if record else 0, 8)
        self.put(p + 0x2030, tags)
        self.put(p + 0x94, prio)
        self.put(p + 0x44, 4 * exiting)
        self.put(p + 0x708, 1)
        self.put(p + 0x70c, 2 - leader)
        self.put(p + 0x2020, runtime, 8)

    def eligibility(self, c):
        rng = random.Random(7)
        for i in range(4000):
            tag = (rng.choice([8, 16, 32, 64, 128, 0, 24, rng.randrange(256)]) |
                   rng.randrange(10) << 8 | rng.choice([0, 0, 1 << 29, 1 << 16, 1 << 20]))
            scene = rng.randrange(8)
            prio = rng.choice([99, 100, 120, 139, 140, 110])
            leader, worker, flag = [rng.randrange(2) for _ in range(3)]
            has, exiting, enabled = rng.randrange(10) != 0, rng.randrange(8) == 0, rng.randrange(10) != 0
            self.task(TASK, tag, prio, leader, exiting, has)
            self.put(self.syms["g_sched_scene"], scene)
            self.put(self.syms["g_trans_sched_enable"], enabled)
            self.put(self.syms["g_ux_kworker_enable"], worker, 8)
            limit = self.run("ux_task_run_limit", {0: TASK})
            runtime = limit + rng.randrange(2)
            self.put(TASK + 0x2020, runtime, 8)
            result = self.run("__is_ux_task", {0: TASK, 1: RESULT, 2: flag})
            data = struct.pack("<QIIIiBBBB", runtime, enabled, scene, tag, prio,
                               has, leader, exiting, worker)
            reason = c.classify(data, flag)
            self.check((c.budget(data), reason, int(reason == 0)),
                       (limit, self.get(RESULT), result), f"eligibility {i}")

    def wakeups(self, c):
        # Isolate ordinary UX. No lock inheritance or stock runqueue list.
        self.put(self.syms["lock_tuner"], 0)
        self.put(self.syms["g_trans_sched_enable"], 1)
        self.put(self.syms["g_sched_scene"], 0)
        self.put(RQ + 0xd10, TASK, 8)
        priorities = [0] + [tag | n for tag in (8, 16, 32, 64, 128) for n in range(8)]
        for a, b in itertools.product(priorities, repeat=2):
            self.task(TASK, 0x500 | a if a else 0)
            self.task(OTHER, 0x500 | b if b else 0)
            self.put(RESULT, 0)
            self.run("android_rvh_check_preempt_wakeup_hook",
                     {0: 0, 1: RQ, 2: OTHER, 3: RESULT, 4: RESULT + 1})
            self.check(c.wake(a, b), {0: 0, 1: 1, 256: 2}[self.get(RESULT)], (a, b))

    def commands(self, c, version):
        from unicorn import arm64_const as arm

        # Enter after lock/usercopy and stop before leaving the critical section.
        start, end = (0x464, 0xb78) if version == "165SP09" else (0x434, 0xae8)
        for scene, cmd in itertools.product(range(8), (0, 1, 4, 7, 0x80000001, 0xffffffff)):
            self.put(self.syms["g_sched_scene"], scene)
            self.put(STACK + 0x48, cmd)
            self.run("trans_sched_ioctl", {}, start, (end,))
            self.check(c.scene(scene, cmd), self.get(self.syms["g_sched_scene"]), (scene, cmd))

        for cmd in range(512):
            stop = self.run("convert_ux_prio", {1: cmd}, 0x40, (0x94, 0x2e4))
            self.check(c.valid_conversion(cmd), int(stop == 0x94), cmd)
            if stop == 0x94:
                for tags in (0x510, 0x100443, 0x7747):
                    self.run("convert_ux_prio", {8: tags, 22: cmd}, 0x180, (0x268,))
                    self.check(c.convert(tags, cmd), self.cpu.reg_read(arm.UC_ARM64_REG_W8),
                               (tags, cmd))

        for tag in (0x4000ff, 0x500440):
            stop = self.run("set_ux_tags_by_pid", {2: tag}, 0x30, (0x1b4, 0x2c8))
            self.check(c.valid_tag(tag), int(stop == 0x1b4), hex(tag))
        for old, cmd in itertools.product((0, 0x400000, 0x100424, 0x500443, 0x523),
                                           (0x4000ff, 0x400000)):
            self.task(TASK, old)
            self.run("abinder_set_ux_tags", {19: TASK, 20: cmd}, 0x44, (0xc4,))
            self.check(c.mark(old, cmd), self.get(TASK + 0x2030), (hex(old), hex(cmd)))
        # Ordinary one-way path after the sender marker check, before flag update.
        for uid in (0, 1000, 10000, 10001, 10500, 10998, 10999, 110001, 0xffffffff):
            stop = self.run("android_vh_binder_proc_transaction_finish_hook",
                            {26: uid}, 0x128, (0x17c, 0x188))
            self.check(c.target(0x400000, uid), int(stop == 0x17c), uid)

        # The receive path reads the destination leader at x23. Stop just
        # before set_ux_share adds the Binder share bit to its fourth argument.
        for leader in (0, 0x400000, 0x523, 0x100413, 0x500443, 0x10041b, 0x2000513):
            self.task(TASK, leader)
            self.run("binder_set_ux_share", {23: TASK}, 0x104, (0x318,))
            self.check(c.share(leader), self.cpu.reg_read(arm.UC_ARM64_REG_W3) | 0x10000,
                       hex(leader))

        valid = []
        for prefix, index, bits in itertools.product((0, 0x100000, 0x2000000, 0x4100000),
                                                     range(8), (8, 16, 24, 32, 64, 128)):
            tag = prefix | (index << 8) | bits
            stop = self.run("set_ux_tags_by_pid", {2: tag}, 0x30, (0x1b4, 0x2c8))
            self.check(c.valid_tag(tag), int(stop == 0x1b4), hex(tag))
            if stop == 0x1b4:
                valid.append(tag)
        valid.append(0x500440)
        self.task(TASK, 0)
        for old, pending, new in itertools.product([0] + [v | 3 for v in valid],
                                                    (0, 0x520), [0] + valid):
            if not old and pending:
                continue
            self.put(TASK + 0x2000, 0x5f545f5343484544, 8)
            self.put(TASK + 0x2188, 0x44454843535f545f, 8)
            self.put(TASK + 0x2030, old)
            self.put(TASK + 0x2038, pending)
            self.run("set_ux_tags_to_task", {20: TASK, 23: new, 24: new}, 0xc8, (0x32c, 0x480))
            self.check(c.update(old, pending, new),
                       self.get(TASK + 0x2030) | self.get(TASK + 0x2038) << 32,
                       (hex(old), hex(pending), hex(new)))


    def binder_sync(self, c):
        """Run the whole stock decision up to its call to set_ux_share."""
        from unicorn import arm64_const as arm

        base = self.syms["binder_set_ux_share"]
        stops = [self.syms[n] - base for n in ("set_ux_share", "update_ux_share_hold")]
        self.put(self.syms["g_trans_sched_enable"], 3)
        self.cpu.reg_write(arm.UC_ARM64_REG_SP_EL0, TASK + 0x8000)
        senders = itertools.product((0, 0x523, 0x500443, 0x600, 0x10523, 0x20523, 0x400000),
                                    (98, 99, 100, 139, 140), (0, 10**12), (0, 2, 3), (0, 1))
        receivers = list(itertools.product((0, 0x523, 0x400000, 0x10523),
                                           (98, 120, 140), (0, 10**12)))
        for (tag, prio, run, depth, leader), scene in itertools.product(senders, (0, 1, 4)):
            self.put(self.syms["g_sched_scene"], scene)
            self.task(TASK, tag, prio, bool(leader), runtime=run)
            self.put(TASK + 0x2034, depth << 4 | bool(depth))
            src = struct.pack("<QIIIiBBBB", run, 3, scene, tag, prio, 1, leader, 0, 0)
            for to_tag, to_prio, to_run in receivers:
                self.task(OTHER, to_tag, to_prio, runtime=to_run)
                dst = struct.pack("<QIIIiBBBB", to_run, 3, scene, to_tag, to_prio, 1, 1, 0, 0)
                stop = self.run("binder_set_ux_share", {0: OTHER, 1: OTHER, 2: TASK, 3: 1, 4: 1},
                                0, (*stops, STOP - base))
                expected = 0
                if stop == stops[0]:
                    if self.cpu.reg_read(arm.UC_ARM64_REG_W1):
                        raise ValueError("Unexpected stock share type")
                    # set_ux_share adds the Binder bit to its tag argument.
                    expected = self.cpu.reg_read(arm.UC_ARM64_REG_W3) | 0x10000
                elif stop == stops[1]:
                    raise ValueError("Synchronous delivery took an extra hold")
                self.check(c.inherit(src, dst, depth), expected,
                           (hex(tag), prio, run, depth, leader, scene, hex(to_tag), to_prio, to_run))


def simulate_driver(device, tmp, cc, late_tag=False):
    sched = device / "drivers/misc/mediatek/sched"
    inherit = (device / "drivers/misc/mediatek/task_turbo/binder_inherit.h").read_text()
    source = (sched / "trans/ux.c").read_text()
    start = source.index("#define UX_MAX_RECORDS")
    end = source.index("static const struct file_operations", start)
    bits = [line for line in inherit.splitlines() if line.startswith("#define MTK_BINDER_")]
    (tmp / "ux.inc").write_text("\n".join(["#define BIT(n) (1U << (n))", *bits, source[start:end]]))
    start = source.index("static void __exit trans_sched_exit(")
    end = source.index("\n}", start) + 2
    (tmp / "exit.inc").write_text(source[start:end] + "\n")
    balance = (sched / "trans/balance.c").read_text()
    start = balance.index("static bool ux_balance_on(")
    end = balance.index("\n}", balance.index("static bool ux_source(", start)) + 2
    setter = balance.index("static int balance_set(")
    setter = balance[setter:balance.index("\n}", setter) + 2]
    (tmp / "balance.inc").write_text(balance[start:end] + "\n" + setter + "\n")
    vip = (sched / "eas/vip.c").read_text()
    start = vip.index("\nfallback:\n", vip.index("void vip_check_preempt_wakeup("))
    end = vip.index("\n}", start)
    (tmp / "fallback.inc").write_text(vip[start:end].split("fallback:", 1)[1])
    binary = tmp / "host"
    subprocess.run([cc, "-std=gnu11", "-O1", "-Wall", "-Werror", "-no-pie",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-I", sched / "trans", "-I", tmp,
                    Path(__file__).with_name("trans-sched-host.c"), "-o", binary], check=True)
    args = [binary]
    if late_tag:
        args.append("--late-tag")
    subprocess.run(args, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("device", type=Path)
    parser.add_argument("stock", type=Path, nargs="*")
    parser.add_argument("--late-tag", action="store_true",
                        help="Test a HAL priority change on an already queued task")
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    if not args.stock and not args.late_tag:
        parser.error("provide a stock module or --late-tag")
    with tempfile.TemporaryDirectory() as tmp:
        simulate_driver(args.device, Path(tmp), args.cc, args.late_tag)
        if not args.stock:
            return
        lib, elf = Path(tmp) / "policy.so", Path(tmp) / "reference.elf"
        subprocess.run([args.cc, "-Wall", "-Werror", "-O2", "-shared", "-fPIC",
                        "-I", args.device / "drivers/misc/mediatek/sched/trans",
                        Path(__file__).with_name("trans-sched.c"), "-o", lib], check=True)
        c = ctypes.CDLL(str(lib))
        c.budget.restype = c.update.restype = ctypes.c_uint64
        c.scene.restype = c.inherit.restype = ctypes.c_uint32
        for ko in args.stock:
            version = STOCK.get(hashlib.sha256(ko.read_bytes()).hexdigest())
            if not version:
                raise ValueError(f"Unknown module {ko}")
            # Resolve internal references for emulation only. Never load the module.
            subprocess.run(["ld.lld", "-m", "aarch64elf", "--unresolved-symbols=ignore-all",
                            "--entry=tran_is_ux_task", "--no-relax", "-Ttext=0x1000000",
                            "-o", elf, ko], check=True)
            ref = Reference(elf)
            ref.eligibility(c)
            ref.wakeups(c)
            ref.commands(c, version)
            ref.binder_sync(c)
            print(version, ref.count, "policy comparisons passed")


if __name__ == "__main__":
    main()
