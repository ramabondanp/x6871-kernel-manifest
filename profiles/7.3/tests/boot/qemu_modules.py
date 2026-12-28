# SPDX-License-Identifier: GPL-2.0-only
"""Plan the load order and the expected result of every packaged module on QEMU."""
from collections import Counter
import errno
from pathlib import PurePath
import re
import subprocess

LISTS = ("modules.load", "single_boot_batch.load", "single_boot_post_vendor.load")
# The trigger would start the in-kernel loader, which cannot skip a module.
TRIGGER = "single_boot_dlkm.ko"
# These crash or hang without the MT6895 device tree, its hardware or EL3 firmware.
SKIPPED = {
    "aee_hangdet.ko": "oops di reboot_set_flag() tanpa DT MTK",
    "scp.ko": "macet tanpa SCP",
    "btif_drv.ko": "macet tanpa BTIF",
    "mtk-lpm-plat-v1-legacy.ko": "SMC ditolak karena VM tidak memiliki EL3",
    "mtk-lpm-dbg-mt6895-legacy.ko": "SMC ditolak karena VM tidak memiliki EL3",
}
# Clean failures with the same cause. Any other result fails the run, success included.
FAILURES = {
    "mt6895_dcm.ko": errno.EPERM,
    "ccmni.ko": errno.EPERM,
    "ccidvfs.ko": errno.ENODEV,
    "cpudvfs.ko": errno.ENODEV,
    "mtk_perf_common.ko": errno.EINVAL,
}
RESULT = re.compile(r"X6871 MODULE (\S+\.ko) errno=(\d+)")


def read_package(dist):
    """Read the load lists and modules.dep from the initramfs covered by SHA256SUMS."""
    data = subprocess.run(["zstd", "-dcq", dist / "initramfs.cpio.zst"], check=True,
                          stdout=subprocess.PIPE).stdout

    def member(name):
        return subprocess.run(["cpio", "-i", "--quiet", "--to-stdout", f"lib/modules/{name}"],
                              input=data, check=True, stdout=subprocess.PIPE).stdout.decode()

    lists = [[PurePath(s).name for s in member(name).split()] for name in LISTS]
    deps = {}
    for line in member("modules.dep").splitlines():
        name, _, rest = line.partition(":")
        deps[PurePath(name).name] = [PurePath(s).name for s in rest.split()]
    return lists, deps


def plan(lists, deps, skipped=SKIPPED, failures=FAILURES):
    """Return {module: expected errno} in load order, dependencies first."""
    expected = {}
    blocked = set(skipped)

    def add(name):
        if name in expected or name in blocked:
            return
        for dep in reversed(deps[name]):
            add(dep)
        if name not in expected:
            # A missing provider leaves unresolved symbols.
            missing = blocked & set(deps[name])
            expected[name] = errno.ENOENT if missing else failures.get(name, 0)
            if expected[name]:
                blocked.add(name)

    for names in lists:
        for name in names:
            if name != TRIGGER:
                add(name)
    unknown = (set(skipped) | set(failures)) - set(deps)
    if not expected or unknown:
        raise ValueError(f"Daftar modul kosong atau pengecualian usang: {sorted(unknown)}")
    return expected


def loader_plan(lists, expected, skipped=SKIPPED):
    """Split the plan for the in-kernel loader, which follows each list literally."""
    names = [[name for name in part if name not in skipped] for part in lists]
    done = set()
    # First-stage init resolves dependencies itself.
    first = {}
    last = max(list(expected).index(name) for name in names[0] if name != TRIGGER)
    for name in list(expected)[:last + 1]:
        first[name] = expected[name]
    done.update(name for name, code in first.items() if not code)
    stages = []
    for part in names[1:]:
        stage = {name: errno.EEXIST if name in done else expected[name] for name in part}
        done.update(name for name, code in stage.items() if not code)
        stages.append(stage)
    return first, *stages


def loader_results(lines, stages):
    """Check counters, every failure, and that phase 2 waits for a real /vendor."""
    prefix = "single_boot_modload: "
    events = [s.removeprefix(prefix) for s in lines
              if s.startswith((prefix, "X6871 LOAD ", "X6871 VENDOR "))]
    expected = [f"X6871 LOAD /lib/modules/{TRIGGER}"]
    for n, stage in enumerate(stages, 1):
        codes = Counter("loaded" if not code else "existed" if code == errno.EEXIST else "failed"
                        for code in stage.values())
        if n == 2:
            expected += ["X6871 VENDOR mount", "stage2 starting"]
        expected += [f"stage{n} {name} failed (-{code})" for name, code in stage.items()
                     if code not in (0, errno.EEXIST)]
        expected.append(f"stage{n} done: loaded={codes['loaded']} existed={codes['existed']} "
                        f"failed={codes['failed']}" + (f" stashed={len(stages[1])}" if n == 1 else ""))
    # Drop the timings and sizes that follow the checked part of each message.
    actual = [re.sub(r"^(stage2 starting) after .*|^(stage\d done: [^(]*?) \(.*", r"\1\2", s)
              for s in events]
    return dict(complete=actual == expected, missing=list((Counter(expected) - Counter(actual)).elements()),
                unexpected=list((Counter(actual) - Counter(expected)).elements()),
                stages=[s for s in actual if " done: " in s])


def results(lines, expected):
    """Compare the console with the plan. A repeated or missing module is a difference."""
    found = [(m[1], int(m[2])) for s in lines if (m := RESULT.fullmatch(s))]
    differs = {name: dict(expected=expected.get(name), actual=code)
               for name, code in found if expected.get(name) != code}
    complete = [name for name, _ in found] == list(expected)
    started = [s.split()[2] for s in lines if re.fullmatch(r"X6871 MODULE \S+\.ko begin", s)]
    count = Counter("loaded" if not code else "failed" for _, code in found)
    return dict(complete=complete and not differs, loaded=count["loaded"], failed=count["failed"],
                differs=differs, last=started[-1] if started else None)
