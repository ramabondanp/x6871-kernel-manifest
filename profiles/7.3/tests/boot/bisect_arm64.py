#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run with git bisect --no-checkout on trusted common revisions only."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PROFILE = Path(__file__).resolve().parents[2]


def verdict(code, report, commit, signature):
    if report["sources"]["common"] != commit:
        return 128
    run = report["runs"][0]
    if code == 0 and run["result"] == "pass":
        return 0
    if code == 1 and run["result"] in ("panic", "failure"):
        if any(signature in fault for fault in run["faults"]):
            return 1
    return 125


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ws", type=Path)
    parser.add_argument("signature", help="teks unik pada baris panic atau kegagalan")
    parser.add_argument("--mode", choices=("boot", "stress"), default="stress")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    ws = args.ws.resolve()
    if not args.signature.strip() or not (ws / "toolchain/bin/clang").is_file():
        parser.error("Periksa workspace dan teks kegagalan")
    commit = subprocess.check_output(["git", "rev-parse", "--verify", "BISECT_HEAD^{commit}"],
                                     text=True).strip()
    out = ws.parent / "out-vm-bisect"
    run = Path(tempfile.mkdtemp(prefix=f"bisect-{commit[:12]}-", dir=ws.parent))
    print(f"{commit} {run}", flush=True)
    with (run / "build.log").open("wb") as log:
        build = subprocess.run([PROFILE / "build.sh", "--pin", f"common={commit}", out],
                               cwd=ws, stdout=log, stderr=subprocess.STDOUT)
    if build.returncode:
        return 125
    # --pin creates a copy with its own full.lock. Validate against that copy.
    vm = ws.parent / "manifest-uji/profiles/7.3/tests/boot/qemu_arm64.py"
    cmd = [sys.executable, "-B", vm, out, run / "vm", "--mode", args.mode]
    if args.debug:
        cmd.append("--debug")
    code = subprocess.run(cmd, cwd=ws).returncode
    if code not in (0, 1):
        return 128
    report = json.loads((run / "vm/report.json").read_text())
    return verdict(code, report, commit, args.signature)


if __name__ == "__main__":
    # Git considers 1..127 except 125 bad. Abort on tool or invocation errors.
    try:
        result = main()
    except SystemExit as exc:
        result = 128 if exc.code else 0
    except Exception as exc:
        print(exc, file=sys.stderr)
        result = 128
    sys.exit(result)
