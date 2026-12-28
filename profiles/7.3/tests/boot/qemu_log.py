# SPDX-License-Identifier: GPL-2.0-only
"""Read the console independently of QEMU's process exit status."""
from collections import Counter
import re
import subprocess

import qemu_modules

PREFIX = re.compile(r"^(?:\[\s*\d+\.\d+\](?:\[\s*[CT]\d+\])?\s*)?")
FAULT = re.compile(
    r"Oops\b|Internal error:|Unable to handle kernel|\bBUG:|"
    r"BUG at |KASAN:|KFENCE:|UBSAN:|KCSAN:|CFI failure|refcount_t:|psi: inconsistent|"
    r"possible circular locking dependency|inconsistent lock state|"
    r"rcu\S*: .*stall|blocked for more than \d+ seconds|(?i:(?:soft|hard) lockup)|"
    r"module verification failed|Kernel panic|not ok \d+|X6871 FAIL"
)
FRAME = re.compile(r"\b([\w.$]+)\+0x([a-f0-9]+)/0x[a-f0-9]+(?: \[([^\]]+)\])?")


# Two read-only interconnect nodes on the audited 20261227-2131 Image.
KNOWN_WARNINGS = {"WARNING: fs/debugfs/file.c:1079 at debugfs_create_str+0x58/0x64": 2}
# Touch drivers queue work that only tpd_probe() initializes. QEMU has no touch node.
MODULE_WARNINGS = {
    "WARNING: kernel/workqueue.c:2456 at __queue_work+0x514/0x6a0": 1,
    "WARNING: kernel/workqueue.c:2532 at __queue_work+0x540/0x790": 1,
}
DEFAULT_ROUNDS = {"sched": 16, "suspend": 3, "churn": 8}
RSEQ_CASES = ("basic_test", "s", "l", "b", "m", "i")


def check_oom(lines, mode, faults):
    """Allow one memcg kill of the named child, only within the test window."""
    events = [s for s in lines if s.startswith(("X6871 OOM ", "oom-kill:")) or
              "invoked oom-killer:" in s or "Killed process " in s]
    if not events:
        return None
    first = re.fullmatch(r"X6871 OOM begin pid=([1-9]\d*)", events[0])
    if mode == "stress" and len(events) == 5 and first:
        pid = first[1]
        if (int(pid) > 1 and events[1].startswith("vm-oom invoked oom-killer:") and
                events[2].startswith("oom-kill:constraint=CONSTRAINT_MEMCG,") and
                f",oom_memcg=/victim,task_memcg=/victim,task=vm-oom,pid={pid}," in events[2] and
                events[3].startswith(f"Memory cgroup out of memory: Killed process {pid} (vm-oom) ") and
                events[4] == f"X6871 OOM end pid={pid} kills=1"):
            return int(pid)
    faults.extend(events)
    return None


def memory_evidence(lines, pid):
    """Require two full module cycles, measured reclaim and a recovered write."""
    pattern = re.compile(r"X6871 RECLAIM swap_bytes=([1-9]\d*) pgscan=([1-9]\d*)")
    matches = [m for line in lines if (m := pattern.fullmatch(line))]
    if not pid or len(matches) != 1:
        return None
    reclaim = matches[0]
    load = ["X6871 LOAD /lib/modules/zsmalloc.ko", "X6871 LOAD /lib/modules/zram.ko"]
    markers = [*load, reclaim[0], f"X6871 OOM begin pid={pid}", f"X6871 OOM end pid={pid} kills=1",
               *load, "X6871 FAULT ENOMEM EIO recovered", "X6871 MODULES cycles=2 busy=2"]
    if [s for s in lines if s in markers] != markers:
        return None
    return dict(swap_bytes=int(reclaim[1]), pgscan=int(reclaim[2]), oom_pid=pid,
                module_cycles=2, recovered=["ENOMEM", "EIO"])


def churn_evidence(lines, rounds, markers, faults):
    """Require every step of each round. An OOM kill outside its round is a fault."""
    zram = ["X6871 LOAD /lib/modules/zsmalloc.ko", "X6871 LOAD /lib/modules/zram.ko"]
    starts = [i for i, s in enumerate(lines) if s.startswith("X6871 CHURN ") and s.endswith(" begin")]
    edges = [0, *starts, len(lines)]
    parts = [lines[a:b] for a, b in zip(edges, edges[1:])]
    check_oom(parts[0], "boot", faults)
    done = 0
    for n, part in enumerate(parts[1:], 1):
        pid = check_oom(part, "stress", faults)
        expected = [f"X6871 CHURN round={n} begin", *zram, f"X6871 OOM begin pid={pid}",
                    f"X6871 OOM end pid={pid} kills=1", *zram, "X6871 BINDER sync=16 oneway=16 dead_reply=1",
                    "X6871 LOAD /kunit.ko", "X6871 LOAD /input_test.ko", "ok 1 input_core",
                    f"X6871 CHURN round={n} crowd=96"]
        if n == rounds:
            expected += markers[1:]
        if [s for s in part if s.startswith("X6871 ") or s in ("ok 1 input_core", markers[-1])] != expected:
            return False, done
        done += 1
    first = [s for s in parts[0] if s.startswith("X6871 ")]
    return done == rounds and first == markers[:1], done


def round_evidence(lines, mode, rounds, markers):
    """Count only complete, contiguous rounds between PID 1 and shutdown."""
    protocol = [s for s in lines if s.startswith(("X6871 ", "PM: suspend entry", "PM: suspend exit"))
                or s == markers[-1]]
    done = 0
    if not protocol or protocol[0] != markers[0]:
        return False, done
    pos = 1
    for n in range(1, rounds + 1):
        if mode == "suspend":
            expected = [f"X6871 SUSPEND round={n} armed", "PM: suspend entry (s2idle)",
                        "PM: suspend exit", f"X6871 RESUME round={n} wake=rtc-pl031 success=1 fail=0"]
        else:
            expected = [f"X6871 SCHED round={n} workers=6 migrations=192"]
        if protocol[pos:pos + len(expected)] != expected:
            return False, done
        pos += len(expected)
        done += 1
    return protocol[pos:] == markers[1:], done


def assess(log, release, mode, debug, strict, code, allowed=KNOWN_WARNINGS, *, rounds=None, modules=None):
    lines = [PREFIX.sub("", line).strip() for line in log.splitlines()]
    faults = [line for line in lines if FAULT.search(line)]
    if mode in ("modules", "loader"):
        first = modules if mode == "modules" else modules[0]
        # Vendor modules are unsigned by design. The kernel says so once, for the first one.
        notice = (f"{next(iter(first)).removesuffix('.ko').replace('-', '_')}: module verification failed: "
                  "signature and/or required key missing - tainting kernel")
        if notice in faults:
            faults.remove(notice)
    memory = memory_evidence(lines, check_oom(lines, mode, faults)) if mode != "churn" else None
    warnings = [line.split(", CPU#")[0] for line in lines if line.startswith("WARNING:")]
    unexpected = Counter(warnings) - Counter({} if strict else allowed)
    notices = [line for line in lines if line.startswith("Problem parsing in-kernel X.509")]
    swap = re.search(r"^X6871 SWAP pages=(\d+)$", "\n".join(lines), re.M)
    pages = int(swap[1]) if swap else 0
    kasan = any("KernelAddressSanitizer initialized (hw-tags, mode=sync," in s for s in lines)
    # Linux 7.3 memiliki empat kasus input_core, Linux 7.4 lima. Semuanya harus lulus.
    kunit = (any(f"# input_core: pass:{n} fail:0 skip:0 total:{n}" in lines for n in (4, 5)) and
             "ok 1 input_core" in lines)
    ipc = "X6871 BINDER sync=16 oneway=16 dead_reply=1"
    binder = [s for s in lines if s.startswith("X6871 BINDER ")] == [ipc]
    shared = "X6871 ASHMEM readonly=1 private=1"
    ashmem = [s for s in lines if s.startswith("X6871 ASHMEM ")] == [shared]
    # Require the markers in order. A reset, truncated log or panic can also exit with 0.
    markers = [f"X6871 PID1 aarch64 {release}", f"X6871 PASS {mode}", "reboot: Power down"]
    if mode == "stress":
        markers[1:1] = [shared, "X6871 MODULES cycles=2 busy=2", ipc]
    stream = iter(lines)
    complete = all(marker in stream and lines.count(marker) == 1 for marker in markers)
    passed = []
    if mode == "kselftest":
        events = [s for s in lines if s.startswith("X6871 ") or s == markers[-1]]
        expected = [markers[0]]
        for name in RSEQ_CASES:
            expected += [f"X6871 KSELFTEST {name} begin", f"X6871 KSELFTEST {name} status=0"]
            if events[:len(expected)] != expected:
                break
            passed.append(name)
        complete = complete and len(passed) == len(RSEQ_CASES) and events == expected + markers[1:]
    packaged = None
    if mode == "modules":
        packaged = qemu_modules.results(lines, modules)
        complete = complete and packaged["complete"]
    loader = None
    if mode == "loader":
        packaged = qemu_modules.results(lines, modules[0])
        loader = qemu_modules.loader_results(lines, modules[1:])
        complete = complete and packaged["complete"] and loader["complete"]
    completed = None
    if mode in DEFAULT_ROUNDS:
        rounds = DEFAULT_ROUNDS[mode] if rounds is None else rounds
        if mode == "churn":
            valid, completed = churn_evidence(lines, rounds, markers, faults)
        else:
            valid, completed = round_evidence(lines, mode, rounds, markers)
        complete = complete and valid
    if any("Kernel panic" in line for line in faults):
        result = "panic"
    elif faults:
        result = "failure"
    elif code is None:
        result = "timeout"
    elif code:
        result = "qemu-error"
    elif not complete or mode == "panic" or (debug and not kasan):
        result = "incomplete"
    elif mode == "stress" and (not pages or not kunit or not memory or not binder or not ashmem):
        result = "incomplete"
    elif unexpected:
        result = "warning"
    else:
        result = "pass"
    return dict(result=result, exit_code=code, faults=faults, warnings=warnings, notices=notices,
                rounds_completed=completed, packaged_modules=packaged, loader=loader, kselftests_passed=passed,
                binder=dict(sync=16, oneway=16, dead_reply=1) if binder else None,
                ashmem=ashmem, memory=memory, unexpected_warnings=dict(unexpected),
                kasan_sync=kasan, input_core=kunit, swap_pages=pages,
                modules=[s for s in lines if s.startswith(("X6871 LOAD ", "Modules linked in:"))])


def compare(old, new):
    """Report changes in the number of diagnostics, ignoring timestamps and CPU IDs."""
    def counts(run):
        return Counter(run["faults"] + run["warnings"] + run["notices"])

    before, after = counts(old), counts(new)
    return dict(previous=old["result"], added=dict(after - before), removed=dict(before - after))


def symbolize(log, vmlinux, llvm):
    """Resolve unique kernel symbols only. Module offsets need their own ELF."""
    frames = {}
    trace = False
    for line in log.splitlines():
        line = PREFIX.sub("", line).strip()
        if line == "Call trace:":
            trace = True
            continue
        # Plain arm64 stack entries are return addresses. Keep the faulting
        # PC and exception frames intact and point callers at the BL instruction.
        trace = trace and bool(FRAME.match(line))
        for m in FRAME.finditer(line):
            if m[3]:
                continue
            offset = int(m[2], 16)
            if trace and m[0] == line and offset >= 4:
                offset -= 4
            frames[m[0]] = (m[1], offset)
    if not frames:
        return {}
    symbols = {name: set() for name, _ in frames.values()}
    table = subprocess.check_output([llvm / "llvm-nm", "--defined-only", vmlinux], text=True)
    for line in table.splitlines():
        row = line.split()
        if len(row) == 3 and row[1] in ("T", "t") and row[2] in symbols:
            symbols[row[2]].add(int(row[0], 16))
    addresses = {label: hex(next(iter(symbols[name])) + off)
                 for label, (name, off) in frames.items() if len(symbols[name]) == 1}
    if not addresses:
        return {}
    locations = subprocess.check_output([llvm / "llvm-addr2line", "-e", vmlinux,
                                         *addresses.values()], text=True).splitlines()
    return dict(zip(addresses, locations, strict=True))
