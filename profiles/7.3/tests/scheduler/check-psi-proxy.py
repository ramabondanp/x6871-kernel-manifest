#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check PSI flags of a proxy donor that sleeps in a memory stall. Run from ws with the build output."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent
LLVM = Path.cwd() / "toolchain/bin"
# TSK_MEMSTALL | TSK_RUNNING | TSK_MEMSTALL_RUNNING | TSK_ONCPU
EXPECTED = ["0x1e"] * 5


def main():
    if len(sys.argv) != 2:
        sys.exit("Pakai: check-psi-proxy.py <direktori-output>")
    out = Path(sys.argv[1]).resolve()
    lab = out / "lab"
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        shutil.copyfile(HERE / "psi-proxy.c", tmp / "psi-proxy.c")
        (tmp / "Makefile").write_text("obj-m := psi-proxy.o\n")
        subprocess.run(["make", "-s", "-C", lab / "kernel", f"M={tmp}", f"LLVM={LLVM}/", "ARCH=arm64",
                        "modules"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([LLVM / "clang", "--target=aarch64-linux-gnu", "-fuse-ld=lld", "-static", "-Os",
                        "-fno-stack-protector", "-fno-builtin", "-nostdlib", "-nostdinc",
                        "-isystem", lab / "common/tools/include/nolibc",
                        "-isystem", lab / "kernel/usr/include", "-Wall", "-Werror",
                        "-o", tmp / "init", HERE / "psi-proxy-init.c"], check=True)
        (tmp / "root").write_text("dir /dev 0755 0 0\nnod /dev/console 0600 0 0 c 5 1\n"
                                  "file /init init 0755 0 0\nfile /psi-proxy.ko psi-proxy.ko 0644 0 0\n")
        generator = next(path for path in (lab / "kernel/usr/gen_init_cpio",
                                           lab / "kernel/scripts/gen_init_cpio") if path.is_file())
        with (tmp / "test.cpio").open("wb") as archive:
            subprocess.run([generator, "-t", "0", "root"], cwd=tmp, stdout=archive, check=True)
        log = subprocess.run(["qemu-system-aarch64", "-machine", "virt,gic-version=3", "-accel", "tcg",
                              "-cpu", "max", "-m", "1024", "-smp", "2", "-display", "none",
                              "-nodefaults", "-no-reboot", "-serial", "stdio", "-nic", "none",
                              "-append", "console=ttyAMA0 rdinit=/init panic=-1 loglevel=7 arm64.nomops",
                              "-kernel", out / "work/dist/Image", "-initrd", tmp / "test.cpio"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, timeout=120,
                             text=True, errors="replace").stdout
    flags = re.findall(r"X6871 PSI flags=(\S+)", log)
    faults = re.findall(r"psi: inconsistent task state!.*|Kernel panic.*|Oops.*", log)
    print("PSI", *flags, *faults, sep="\n  ")
    if flags != EXPECTED or faults or "X6871 PSI done" not in log:
        sys.exit("GAGAL: status PSI tidak konsisten atau log tidak lengkap")
    print("OK: status memstall bertahan pada 5 putaran")


if __name__ == "__main__":
    main()
