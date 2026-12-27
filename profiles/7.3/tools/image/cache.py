#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""A warm image build may change the packed modules, never its kernel inputs."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

PROFILE = Path(__file__).resolve().parents[2]
TRIGGER = PROFILE.parents[1] / "tools/single-boot"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def patch_files(folder):
    series = folder / "series"
    return [series] + [folder / row for row in series.read_text().splitlines()
                       if row and not row.startswith("#")]


def inputs(lab, work):
    common, gki = lab / "common", lab / "gki"
    if git(common, "diff", "--name-only") or git(common, "ls-files", "--others", "--exclude-standard"):
        raise ValueError("Salinan common berubah")
    files = [
        *(PROFILE / "tools/image" / name for name in ("relink.sh", "reuse.py")),
        *patch_files(PROFILE / "patches/single-boot"),
        TRIGGER / "single_boot_dlkm.c", TRIGGER / "Makefile",
        *(gki / name for name in ("env.sh", "toolchain.lock", ".config", "vmlinux.symvers",
                                  "signing_key.x509", "abi_symbollist.raw",
                                  "include/config/kernel.release")),
        lab / "evidence/relink.json",
    ]
    return dict(version=5, pin=git(common, "rev-parse", "HEAD"), tree=git(common, "write-tree"),
                lab=str(lab), work=str(work),
                files={str(f.relative_to(PROFILE.parents[1]) if f.is_relative_to(PROFILE.parents[1]) else f):
                       digest(f) for f in files})


def outputs(work):
    # Also bind intermediate .o/.cmd files: Kbuild trusts their timestamps.
    # Metadata is enough for an unmodified tree. Hashing every file took longer
    # than copying the kernel again. ctime also exposes edits that restore the mtime.
    h = hashlib.sha256()
    for name in ("out", "trigger"):
        root = work / name
        if root.is_symlink() or not root.is_dir():
            raise ValueError(f"Isi work tidak valid: {root}")
        for path in sorted(root.rglob("*")):
            if path.is_symlink():
                value = "link:" + os.readlink(path)
            elif path.is_file():
                info = path.stat()
                value = (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino)
            else:
                continue
            h.update(f"{path.relative_to(work)}\0{value}\0".encode())
    return h.hexdigest()


def payload(work):
    return dict(level=os.getenv("ZSTD_LEVEL", "19"), cpio=digest(work / "initramfs.cpio"),
                zstd=digest(work / "initramfs.cpio.zst"))


def reuse_image(work, archive):
    """The packed initramfs is reproducible, so compare the new archive itself."""
    old = json.loads((work / ".cache-pending.json").read_text())["payload"]
    return old is not None and old == payload(work) and digest(archive) == old["cpio"]


def start(work, current, warm):
    receipt = work / ".cache.json"
    if warm:
        if not receipt.is_file() or receipt.is_symlink():
            raise ValueError("Cache image belum lengkap, gunakan direktori baru")
        previous = json.loads(receipt.read_text())
        if previous["inputs"] != current or previous["outputs"] != outputs(work):
            raise ValueError("Masukan atau salinan kernel berubah, gunakan direktori baru")
        receipt.unlink()  # Never reuse a partially overwritten build.
    with (work / ".cache-pending.json").open("x") as stream:
        json.dump(dict(inputs=current, payload=previous["payload"] if warm else None), stream)


def finish(work, current):
    pending = work / ".cache-pending.json"
    if json.loads(pending.read_text())["inputs"] != current:
        raise ValueError("Masukan berubah selama build")
    state = dict(inputs=current, outputs=outputs(work), payload=payload(work))
    pending.write_text(json.dumps(state, sort_keys=True))
    pending.replace(work / ".cache.json")


if __name__ == "__main__":
    mode, lab, work = sys.argv[1:]
    work = Path(work)
    try:
        current = inputs(Path(lab), work)
        if mode == "save":
            finish(work, current)
        elif mode in ("cold", "warm"):
            start(work, current, mode == "warm")
        else:
            raise ValueError(mode)
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"Cache image: {exc}")
