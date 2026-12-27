#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Decide what one X6871 output can reuse. The caller holds the directory lock on fd 5."""
from contextlib import ExitStack
import fcntl
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

PROFILE = Path(__file__).resolve().parents[2]
M4 = runpy.run_path(str(PROFILE / "tools/single-boot/m4cache.py"))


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
    for path in root.iterdir():
        if path.is_symlink() or path.is_mount():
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
    receipt = work / ".m4-cache.json"
    if receipt.is_symlink() or not receipt.is_file() or (work / ".m4-inputs").exists():
        return False
    try:
        return json.loads(receipt.read_text())["inputs"] == M4["inputs"](lab, work)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def discard(path):
    if path.exists():
        print(f"[out] Bersihkan {path}", file=sys.stderr)
        shutil.rmtree(path)


def prepare(root, ws, config_key, kernel_key, clean):
    """Pin and patch changes are rebuilt by Kbuild. Other changes need a new lab."""
    check_root(root, ws)
    lab, work, audit = (root / name for name in ("lab", "work", "audit"))
    with ExitStack() as stack:
        lock_existing(stack, root / "lab.pipeline.lock")
        lock_existing(stack, work, directory=True)
        lock_existing(stack, lab / ".full.lock")
        discard(audit)
        if clean or not matches(lab / ".config-key", config_key):
            discard(work)
            discard(lab)
        elif not matches(lab / ".kernel-key", kernel_key) or not reusable_work(lab, work):
            discard(work)


if __name__ == "__main__":
    try:
        out, config, kernel, reset = sys.argv[1:]
        prepare(Path(out), Path.cwd(), config, kernel, reset == "1")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Output 7.3: {exc}")
