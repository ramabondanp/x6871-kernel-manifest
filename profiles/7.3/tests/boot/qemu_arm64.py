#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Boot the locally audited Single Boot Image on QEMU virt. Run from ws."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

from qemu_log import DEFAULT_ROUNDS, KNOWN_WARNINGS, MODULE_WARNINGS, assess, compare, symbolize
from qemu_modules import SKIPPED, loader_plan, plan, read_package
from qemu_vm import run_vm

PROFILE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROFILE / "tools"))
from helpers import digest, require
from image.export_boot import audited_package
from verify.single_boot import verify_signature

INIT = Path(__file__).with_name("arm64-init.c").resolve()
LLVM = Path.cwd() / "toolchain/bin"
QEMU = "qemu-system-aarch64"


def build_kselftests(tmp, lab):
    """Use the kernel's rseq sources without requiring a target root filesystem."""
    tools = lab / "common/tools"
    src = tools / "testing/selftests/rseq"
    compiler = "aarch64-linux-gnu-gcc"
    require(shutil.which(compiler), "Mode kselftest perlu gcc-aarch64-linux-gnu dan libc6-dev-arm64-cross")
    flags = [compiler, "-static", "-O2", "-Wall", "-I.", "-I..", "-I", lab / "kernel/usr/include",
             "-I", tools / "include", "-I", tools / "arch/arm64/include"]
    targets = {"basic_test": ["basic_test.c"],
               "param_test_mm_cid": ["-DBUILDOPT_RSEQ_PERCPU_MM_CID", "param_test.c"]}
    for name, args in targets.items():
        subprocess.run([*flags, *args, "rseq.c", "-pthread", "-ldl", "-o", tmp / name],
                       cwd=src, check=True)
    return {name: digest(tmp / name) for name in targets}


def initrd(tmp, lab, dist, mode, kselftests=(), planned=()):
    subprocess.run([LLVM / "clang", "--target=aarch64-linux-gnu", "-fuse-ld=lld", "-static",
                    "-Os", "-fno-stack-protector", "-fno-builtin", "-nostdlib", "-nostdinc",
                    "-isystem", lab / "common/tools/include/nolibc", "-isystem",
                    lab / "kernel/usr/include", "-Wall", "-Werror", "-o", tmp / "init", INIT],
                   check=True)
    entries = [f"dir /{d} 0755 0 0" for d in ("dev", "sys", "proc", "binderfs", "scratch", "cg")]
    entries += ["nod /dev/console 0600 0 0 c 5 1", "nod /dev/kmsg 0600 0 0 c 1 11",
                "file /init init 0755 0 0"]
    entries.extend(f"file /{name} {name} 0755 0 0" for name in kselftests)
    for name, part in zip(("modules.list", "batch.list", "late.list"), planned):
        (tmp / name).write_text("".join(f"{module}\n" for module in part))
        entries.append(f"file /{name} {name} 0644 0 0")
    modules = {}
    if mode in ("stress", "churn"):
        cert = tmp / "cert.pem"
        subprocess.run(["openssl", "x509", "-inform", "DER", "-in", dist / "signing_key.x509",
                        "-out", cert], check=True)
        for name in ("kunit.ko", "input_test.ko"):
            shutil.copyfile(lab / "gki" / name, tmp / name)
            verify_signature(tmp / name, cert, tmp)
            modules[name] = digest(tmp / name)
            entries.append(f"file /{name} {name} 0644 0 0")
    (tmp / "root").write_text("\n".join(entries) + "\n")
    # Linux 7.4 memindahkan gen_init_cpio dari usr ke scripts.
    generator = next((path for path in (lab / "kernel/usr/gen_init_cpio",
                                        lab / "kernel/scripts/gen_init_cpio") if path.is_file()), None)
    require(generator, "gen_init_cpio tidak ada di hasil build kernel")
    with (tmp / "test.cpio").open("wb") as archive:
        subprocess.run([generator, "-t", "0", "root"],
                       cwd=tmp, stdout=archive, check=True)
    return modules


def build_id(vmlinux, image):
    notes = subprocess.check_output([LLVM / "llvm-readelf", "-n", vmlinux], text=True)
    match = re.search(r"Build ID: ([0-9a-f]+)", notes)
    require(match and b"GNU\0" + bytes.fromhex(match[1]) in image.read_bytes(),
            "Build ID vmlinux tidak cocok dengan Image")
    return match[1]


def baseline_warnings(baseline, scenario):
    if baseline is None:
        return KNOWN_WARNINGS | (MODULE_WARNINGS if scenario["mode"] in ("modules", "loader") else {})
    runs = baseline["runs"]
    require(baseline["scenario"] == scenario, "Skenario pembanding berbeda")
    require(runs and len(runs) == baseline["repeat"] and
            all(run["result"] == "pass" for run in runs), "Pembanding harus lulus seluruh putaran")
    return runs[0]["warnings"]


def run(args, tmp):
    dist = args.out / "work/dist"
    vmlinux = args.out / "work/out/vmlinux"
    audit = json.loads((args.out / "audit/report.json").read_text())
    info, hashes = audited_package(dist, audit)
    image = dist / "Image"
    release = info["kernel_release"]
    machine = "virt,gic-version=3"
    cmdline = ("earlycon=pl011,0x9000000 console=ttyAMA0,115200 rdinit=/init "
               "panic=-1 oops=panic loglevel=7 printk.devkmsg=on")
    # X6871 has no FEAT_MOPS. QEMU before 8.2.8, 9.1.2 and 9.2 may also run SETM past
    # the end and zero the guest's RAM (fixed by QEMU commit bab209af3503).
    cmdline += " arm64.nomops"
    if args.debug:
        machine += ",mte=on"
        cmdline += " kasan=on kasan.mode=sync kasan.fault=panic"
    if args.append:
        cmdline += " " + args.append
    cmdline += " -- " + args.mode
    if args.rounds is not None:
        cmdline += f" {args.rounds}"
    options = ["-machine", machine, "-accel", "tcg", "-cpu", "max", "-m", "2048", "-smp", "2",
               "-display", "none", "-nodefaults", "-no-reboot", "-monitor", "none",
               "-serial", "stdio", "-nic", "none", "-append", cmdline]
    version = subprocess.check_output([QEMU, "--version"], text=True).splitlines()[0]
    scenario = dict(mode=args.mode, debug=args.debug, strict=args.strict_warnings,
                    qemu=version, options=options, init_sha256=digest(INIT),
                    headers={path.name: digest(path) for path in sorted(INIT.parent.glob("arm64-*.h"))})
    if args.rounds is not None:
        scenario["rounds"] = args.rounds
    if args.mode == "kselftest":
        scenario["kselftests"] = build_kselftests(tmp, args.out / "lab")
    planned = None
    if args.mode in ("modules", "loader"):
        lists, deps = read_package(dist)
        planned = plan(lists, deps)
        if args.mode == "loader":
            planned = loader_plan(lists, planned)
        scenario["skipped_modules"] = SKIPPED
    baseline = None
    if args.baseline:
        baseline = json.loads(args.baseline.read_text())
    allowed = baseline_warnings(baseline, scenario)
    report = dict(scenario=scenario, release=release, package_sha256=audit["package_sha256"],
                  image_sha256=hashes["Image"], build_id=build_id(vmlinux, image),
                  sources={k: info[k] for k in ("common", "kernel_commit", "vendor_commit")},
                  test_modules=initrd(tmp, args.out / "lab", dist, args.mode,
                                      scenario.get("kselftests", ()), (planned,) if args.mode == "modules" else planned or ()),
                  timeout=args.timeout, repeat=args.repeat, runs=[])
    if baseline:
        report["baseline_sha256"] = baseline["package_sha256"]
    logs = []
    output = args.report / "report.json"
    for n in range(1, args.repeat + 1):
        serial = args.report / f"serial-{n:02}.log"
        start = time.monotonic()
        with serial.open("xb") as log:
            dump = args.report / f"ram-{n:02}.elf" if args.dump else None
            code, saved = run_vm([QEMU, *options, "-kernel", image, "-initrd", tmp / "test.cpio"],
                                 log, args.timeout, tmp, dump)
        text = serial.read_text(errors="replace")
        result = assess(text, release, args.mode, args.debug, args.strict_warnings, code, allowed,
                        rounds=args.rounds, modules=planned)
        result.update(seconds=round(time.monotonic() - start, 2), serial=serial.name)
        if saved:
            result["ram"] = dump.name
        if baseline:
            result["changes"] = compare(baseline["runs"][0], result)
        report["runs"].append(result)
        output.write_text(json.dumps(report, indent=2) + "\n")
        progress = f" rounds={result['rounds_completed']}/{args.rounds}" if args.rounds else ""
        if planned:
            packaged = result["packaged_modules"]
            progress = f" loaded={packaged['loaded']} failed={packaged['failed']}"
            if result["loader"]:
                progress += " " + "; ".join(result["loader"]["stages"])
        print(f"{serial.name} {result['result']} {result['seconds']}s{progress} "
              f"warnings={len(result['warnings'])} notices={len(result['notices'])} "
              f"swap={result['swap_pages']} input_core={result['input_core']} "
              f"kasan_sync={result['kasan_sync']}", flush=True)
        logs.append(text)
        if result["result"] != "pass":
            messages = result["unexpected_warnings"] if result["result"] == "warning" else result["faults"]
            if planned:
                print(f"modul terakhir={packaged['last']} beda={packaged['differs']}", file=sys.stderr)
                if result["loader"]:
                    print(f"pemuat kurang={result['loader']['missing']} "
                          f"lebih={result['loader']['unexpected']}", file=sys.stderr)
            print(*(messages or text.splitlines()[-4:]), sep="\n", file=sys.stderr)
            break
    locations = symbolize("\n".join(logs), vmlinux, LLVM)
    prefix = str(args.out / "lab/common") + "/"
    report["locations"] = {k: v.removeprefix(prefix).removeprefix("kernel/common/")
                           for k, v in locations.items()}
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(output)
    return int(result["result"] != "pass")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("report", type=Path, help="direktori baru di luar output build")
    parser.add_argument("--mode", choices=("boot", "stress", "panic", "kselftest", "modules", "loader",
                                           *DEFAULT_ROUNDS),
                        default="boot")
    parser.add_argument("--rounds", type=int, help="putaran per boot, 1–256 (" + ", ".join(DEFAULT_ROUNDS) + ")")
    parser.add_argument("--debug", action="store_true", help="aktifkan MTE dan KASAN sinkron")
    parser.add_argument("--append", help="opsi kernel tambahan, misalnya page_owner=on")
    parser.add_argument("--dump", action="store_true", help="simpan RAM VM saat panic atau macet")
    parser.add_argument("--strict-warnings", action="store_true")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=180, help="detik per boot")
    parser.add_argument("--baseline", type=Path, help="bandingkan dengan boot pertama di report.json")
    args = parser.parse_args()
    if args.rounds is None:
        args.rounds = DEFAULT_ROUNDS.get(args.mode)
    elif args.mode not in DEFAULT_ROUNDS or not 1 <= args.rounds <= 256:
        parser.error("--rounds perlu mode " + "/".join(DEFAULT_ROUNDS) + " dan nilai 1–256")
    if args.append and "--" in args.append.split():
        parser.error("--append tidak boleh memuat --")
    args.out, args.report = args.out.resolve(), args.report.resolve()
    require(args.timeout > 0 and args.repeat > 0, "Batas waktu dan pengulangan harus positif")
    require(not args.report.is_relative_to(args.out), "Pisahkan laporan dari output build")
    fd = os.open(args.out, os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        args.report.mkdir(mode=0o700, parents=True)
        with tempfile.TemporaryDirectory(dir=args.report) as directory:
            return run(args, Path(directory))
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        print(f"QEMU ARM64: {exc}", file=sys.stderr)
        sys.exit(2)
