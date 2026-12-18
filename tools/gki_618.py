# SPDX-License-Identifier: GPL-2.0-only
"""Input and output checks for the 6.18 Kleaf maintenance tools."""

import argparse
from pathlib import Path
import re
import shutil
import tempfile


def gki_tree(value: str) -> Path:
    root = Path(value)
    try:
        makefile = (root / "Makefile").read_text()
    except OSError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    version = dict(re.findall(r"^(VERSION|PATCHLEVEL)\s*=\s*(\d+)\s*$", makefile, re.M))
    if version != {"VERSION": "6", "PATCHLEVEL": "18"} or not (root / "include/linux/module.h").is_file():
        raise argparse.ArgumentTypeError(f"expected a Linux 6.18 source tree in {root}")
    return root


def write_bzl(path: Path, text: str) -> None:
    """Replace the destination only after the complete file is on disk."""
    path = path.resolve()
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_text(text)
        if path.exists():
            shutil.copymode(path, staged)
        staged.replace(path)
