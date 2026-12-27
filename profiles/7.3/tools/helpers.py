# SPDX-License-Identifier: GPL-2.0-only
"""Small functions shared by the 7.3 tools."""
import hashlib
import os
from pathlib import Path
import subprocess

# Profil lain memakai alat ini dengan pin, patch dan acuan ABI sendiri.
PROFILE = Path(os.environ.get("X6871_PROFILE") or Path(__file__).resolve().parents[1])
MANIFEST = Path(__file__).resolve().parents[3]


def device_list(name):
    """Find a module list. The active profile may adjust the shared X6871 list."""
    local = PROFILE / "devices/x6871" / name
    return local if local.is_file() else MANIFEST / "devices/x6871" / name


def builtin_modules(modinfo):
    """Read module names that built-in code already owns from modules.builtin.modinfo."""
    return {row.split(b".", 1)[0].decode().replace("-", "_")
            for row in modinfo.read_bytes().split(b"\0") if row}


def setting(name):
    """Read one literal value from the active profile.env."""
    for line in (PROFILE / "profile.env").read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep and key == name:
            return value.strip("\"'")
    raise ValueError(f"{name} belum ada di profile.env")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()
