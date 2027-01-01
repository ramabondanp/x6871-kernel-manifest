#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Decide what one X6871 output can reuse. The caller holds the directory lock on fd 5."""
from contextlib import ExitStack
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from image import cache


def mount_points(mountinfo=Path("/proc/self/mountinfo")):
    """List mounts as the kernel sees them.

    Path.is_mount() compares device numbers, which differ for regular files on
    overlayfs with layers from several filesystems and match for bind mounts.
    """
    return {Path(os.fsdecode(re.sub(rb"\\([0-7]{3})", lambda code: bytes([int(code[1], 8)]),
                                    row.split(b" ")[4])))
            for row in mountinfo.read_bytes().split(b"\n") if row}


def check_root(root, ws):
    marker = root / ".x6871-7.3"
    identity = [str(ws), str(root)]
    if root.is_symlink() or root.resolve() != root or not os.path.samestat(root.stat(), os.fstat(5)):
        raise ValueError("Lokasi output berubah")
    if root.stat().st_uid != os.geteuid():
        raise ValueError("Pemilik output tidak sesuai")
    if root.stat().st_mode & 0o022:
        raise ValueError("Direktori output harus privat")
    if not any(root.iterdir()):
        with marker.open("x") as stream:
            json.dump(identity, stream)
    # Penanda lama masih memuat path profil di belakang identitas ini.
    if marker.is_symlink() or not marker.is_file() or json.loads(marker.read_text())[:2] != identity:
        raise ValueError("Gunakan direktori kosong atau output milik workspace 7.3 ini")
    mounts = mount_points()
    for path in root.iterdir():
        if path.is_symlink() or path in mounts:
            raise ValueError(f"Symlink atau mount di root output: {path}")
    for name in ("lab", "work", "audit"):
        path = root / name
        if path.exists() and not path.is_dir():
            raise ValueError(f"Direktori tidak valid: {path}")


def lock_existing(stack, path, directory=False):
    if path.is_symlink():
        raise ValueError(f"Symlink pada kunci: {path}")
    if path.exists():
        if not directory and not path.is_file():
            raise ValueError(f"Kunci tidak valid: {path}")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | (os.O_DIRECTORY if directory else 0))
        stack.callback(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def matches(path, key):
    return not path.is_symlink() and path.is_file() and path.read_text().strip() == key


def reusable_work(lab, work):
    receipt = work / ".cache.json"
    if receipt.is_symlink() or not receipt.is_file() or (work / ".cache-pending.json").exists():
        return False
    try:
        return json.loads(receipt.read_text())["inputs"] == cache.inputs(lab, work)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def discard(path):
    if path.exists():
        print(f"[out] Bersihkan {path}", file=sys.stderr)
        shutil.rmtree(path)


def prepare(root, ws, config_key, kernel_key, clean, stage="all"):
    """Pin and patch changes are rebuilt by Kbuild. Other changes need a new lab."""
    check_root(root, ws)
    lab, work, audit = (root / name for name in ("lab", "work", "audit"))
    with ExitStack() as stack:
        lock_existing(stack, root / "lab.pipeline.lock")
        lock_existing(stack, work, directory=True)
        lock_existing(stack, lab / ".full.lock")
        same_config = matches(lab / ".config-key", config_key)
        discard(audit)
        if clean or not same_config:
            if lab.exists() and not clean:
                print("[out] Toolchain atau format lab berubah, bangun dari nol", file=sys.stderr)
            discard(work)
            discard(lab)
        elif stage != "audit" and (not matches(lab / ".kernel-key", kernel_key) or
                                   not reusable_work(lab, work)):
            discard(work)


if __name__ == "__main__":
    try:
        out, config, kernel, reset, stage = sys.argv[1:]
        prepare(Path(out), Path.cwd(), config, kernel, reset == "1", stage)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Output 7.3: {exc}")
