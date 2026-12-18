#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Stage the recovery module set from a fresh kernel build.

The packer ramdisk must never be filled from an old unpacked image: that is
how a stale panel driver once got back into a USB-replug image.  This script
takes the module list committed in devices/<device>/recovery-modules.txt,
resolves every module from the Bazel staging tree that was just built, strips
debug info, and regenerates modules.dep/alias/softdep with depmod.

Usage:
    tools/repack/stage-recovery-modules.py \
        --staging <staging>/lib/modules/6.18.x-... \
        --list devices/x6871/recovery-modules.txt \
        --load-list devices/x6871/modules.load \
        --recovery-load-list devices/x6871/modules.load.recovery \
        --dest <packer>/build/unzip_boot/root.1/lib/modules
"""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from module_list import index_modules, read_depmod, read_module_list


def die(msg):
    print("ERROR: " + msg, file=sys.stderr)
    raise SystemExit(1)


def read_names(path):
    names = read_module_list(path, basename_only=False)
    if len(names) != len(set(names)):
        die("duplicate entry in %s" % path)
    return names


def stage_modules(index, names, dest, strip):
    for name in names:
        src = index[name]
        dst = os.path.join(dest, name)
        shutil.copy2(src, dst)
        subprocess.run([strip, "--strip-debug", dst], check=True)
    return len(names)


def run_depmod(root, version, depmod, names):
    moddir = root / "lib" / "modules" / version
    proc = subprocess.run([depmod, "-b", root, version],
                          text=True, capture_output=True)
    if proc.returncode:
        die("depmod gagal: " + proc.stderr.strip())
    for line in proc.stderr.splitlines():
        if "modules.builtin" not in line and "modules.order" not in line:
            print("[stage] depmod: " + line, file=sys.stderr)

    for filename in ("modules.alias", "modules.softdep"):
        if not (moddir / filename).is_file():
            die("depmod tidak menghasilkan " + filename)
    dep_file = moddir / "modules.dep"
    _, lines = read_depmod(dep_file, names, "/lib/modules")
    dep_file.write_text("\n".join(lines) + "\n")
    return len(lines)


def publish(staged, dest):
    if not dest.exists():
        staged.rename(dest)
        return
    shutil.copymode(dest, staged)
    # Keep the old tree outside the scratch directory until the swap succeeds.
    previous = Path(tempfile.mkdtemp(prefix=".previous-", dir=dest.parent))
    try:
        dest.replace(previous)
    except OSError:
        previous.rmdir()
        raise
    try:
        staged.rename(dest)
    except BaseException:
        previous.rename(dest)
        raise
    shutil.rmtree(previous)


def resolve_load_list(src, present):
    entries = read_module_list(src, basename_only=False)
    if not entries:
        die(f"daftar muat kosong: {src}")
    missing = [entry for entry in entries if entry not in present]
    if missing:
        die("%s: modul tidak ada di set recovery: %s" % (src, ", ".join(missing)))
    return entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", required=True)
    ap.add_argument("--list", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--load-list")
    ap.add_argument("--recovery-load-list")
    ap.add_argument("--strip", default="llvm-strip")
    ap.add_argument("--depmod", default="depmod")
    ap.add_argument("--version", default=None)
    args = ap.parse_args()

    if not os.path.isdir(args.staging):
        die("staging tidak ada: " + args.staging)
    version = args.version or os.path.basename(os.path.normpath(args.staging))
    if "/" in version or not version.startswith(("6.18.", "7.")):
        die("nama staging bukan versi kernel: " + version)

    dest = Path(args.dest)
    if dest.parts[-2:] != ("lib", "modules"):
        die("--dest harus berakhir dengan /lib/modules: " + args.dest)
    if dest.is_symlink() or dest.parent.is_symlink() or dest.resolve() == Path("/lib/modules").resolve():
        die("--dest harus berupa direktori ramdisk, tanpa symlink lib atau modules")
    if dest.exists() and not dest.is_dir():
        die("--dest bukan direktori: " + args.dest)
    names = read_names(args.list)
    if not names:
        die("daftar modul kosong: " + args.list)
    staging, dest = Path(args.staging).resolve(), dest.resolve()
    if dest == staging or dest in staging.parents or staging in dest.parents:
        die("--dest tidak boleh tumpang tindih dengan --staging")
    index = index_modules(args.staging)
    missing = [n for n in names if n not in index]
    if missing:
        die("modul tidak ada di staging: " + ", ".join(missing))

    present = set(names)
    load_lists = {
        filename: resolve_load_list(src, present)
        for filename, src in (
            ("modules.load", args.load_list),
            ("modules.load.recovery", args.recovery_load_list),
        )
        if src
    }

    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".recovery-", dir=dest.parent) as tmp:
        root = Path(tmp)
        staged = root / "lib" / "modules" / version
        staged.mkdir(parents=True)
        count = stage_modules(index, names, staged, args.strip)
        dep_count = run_depmod(root, version, args.depmod, names)
        for filename, entries in load_lists.items():
            (staged / filename).write_text("\n".join(entries) + "\n")
            print("[stage] %s: %d entri" % (filename, len(entries)))

        if {p.name for p in staged.glob("*.ko")} != present:
            die("isi dest tidak sama dengan daftar modul")
        publish(staged, dest)
    print("[stage] %d modul, modules.dep %d entri, sumber %s"
          % (count, dep_count, args.staging))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        die(str(exc))
