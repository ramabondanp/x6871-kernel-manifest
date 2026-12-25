# SPDX-License-Identifier: GPL-2.0-only
"""Locate tools from the Clang release pinned by the GKI sources."""
from pathlib import Path
import re


def clang_tool(ws, name):
    constants = (Path(ws) / "common/bazel/constants.scl").read_text()
    version = re.search(r'^CLANG_VERSION="([^"]+)"$', constants, re.MULTILINE)
    if version is None:
        raise ValueError("CLANG_VERSION tidak ditemukan")
    tool = Path(ws) / f"prebuilts/clang/host/linux-x86/clang-{version[1]}/bin/{name}"
    if not tool.is_file():
        raise ValueError(f"Alat Clang tidak tersedia: {tool}")
    return tool
