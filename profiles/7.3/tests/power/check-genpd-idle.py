#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check that an idle mtk-scpsys domain can power off. Run from ws with the build output."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).parent
LLVM = Path.cwd() / "toolchain/bin"
SOURCE = Path.cwd() / "kernel_device_modules-7.3/drivers/soc/mediatek/mtk-scpsys.c"


def scpsys_flags():
    """Return the flags that init_scp() sets on every domain."""
    body = SOURCE.read_text().split("struct scp *init_scp(", 1)[1].split("\n}\n", 1)[0]
    return " | ".join(re.findall(r"^\t\tgenpd->flags \|= (\w+);", body, re.M)) or "0"


def main():
    if len(sys.argv) != 2:
        sys.exit("Pakai: check-genpd-idle.py <direktori-output>")
    out = Path(sys.argv[1]).resolve()
    flags = scpsys_flags()
    lab = out / "lab"
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        shutil.copyfile(HERE / "genpd-idle.c", tmp / "genpd-idle.c")
        (tmp / "Makefile").write_text("obj-m := genpd-idle.o\n")
        (tmp / "scpsys-flags.h").write_text(f"#define SCPSYS_FLAGS ({flags})\n")
        subprocess.run(["make", "-s", "-C", lab / "kernel", f"M={tmp}", f"LLVM={LLVM}/", "ARCH=arm64",
                        "modules"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([LLVM / "clang", "--target=aarch64-linux-gnu", "-fuse-ld=lld", "-static", "-Os",
                        "-fno-stack-protector", "-fno-builtin", "-nostdlib", "-nostdinc",
                        "-isystem", lab / "common/tools/include/nolibc",
                        "-isystem", lab / "kernel/usr/include", "-Wall", "-Werror",
                        "-o", tmp / "init", HERE / "genpd-idle-init.c"], check=True)
        (tmp / "root").write_text("dir /dev 0755 0 0\nnod /dev/console 0600 0 0 c 5 1\n"
                                  "file /init init 0755 0 0\nfile /genpd-idle.ko genpd-idle.ko 0644 0 0\n")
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
    result = re.findall(r"X6871 GENPD (.*)", log)
    faults = re.findall(r"Kernel panic.*|Oops.*", log)
    print(f"GENPD flags={flags}", *result, *faults, sep="\n  ")
    if [line.strip() for line in result] != ["ret=0 off=1 status=off"] or faults:
        sys.exit("GAGAL: domain menganggur tetap menyala")
    print("OK: domain menganggur dimatikan")


if __name__ == "__main__":
    main()
