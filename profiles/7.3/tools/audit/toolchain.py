# SPDX-License-Identifier: GPL-2.0-only
"""Locate tools from the pinned toolchain in the workspace."""
from pathlib import Path


def clang_tool(ws, name):
    tool = Path(ws) / "toolchain/bin" / name
    if not tool.is_file():
        raise ValueError(f"Alat Clang tidak tersedia: {tool}")
    return tool
