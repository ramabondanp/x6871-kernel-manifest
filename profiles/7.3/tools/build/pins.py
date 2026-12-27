#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Baca dan periksa pin sumber profil di full.lock."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from helpers import PROFILE

LOCK = PROFILE / "full.lock"
KEYS = {"common_commit", "common_tree", "aosp_commit", "commit", "tree",
        "vendor_commit", "vendor_tree"}


def read_lock(path=LOCK):
    pins = {}
    for line in Path(path).read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        if key in pins or not re.fullmatch(r"[0-9a-f]{40}", value):
            raise ValueError(f"Pin tidak valid di full.lock: {key}")
        pins[key] = value
    if pins.keys() != KEYS:
        raise ValueError(f"Isi full.lock tidak lengkap: {sorted(pins.keys() ^ KEYS)}")
    if pins["common_commit"] == pins["aosp_commit"]:
        raise ValueError("Pin fork common sama dengan dasar AOSP")
    return pins


def common_pins(path=LOCK):
    """Pin fork common dan commit AOSP yang menjadi dasarnya."""
    pins = read_lock(path)
    return pins["common_commit"], pins["aosp_commit"]


if __name__ == "__main__":
    try:
        lock = read_lock()
        for name in sys.argv[1:]:
            print(lock[name])
    except (KeyError, OSError, ValueError) as exc:
        sys.exit(f"full.lock: {exc}")
