#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Ekstrak path, compatible, status efektif dan nama DTS ke TSV.

Masukan berupa DTS hasil dekompilasi. Fragmen overlay tetap terpisah
dari DTB dasar. Skrip ini tidak menerapkan overlay ke target phandle.
"""

import argparse
from pathlib import Path
import re

# Delimiters inside strings and comments must not affect the node stack.
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|/\*.*?\*/|//[^\n]*|[{};]', re.S)
LABEL = re.compile(r"^(?:[A-Za-z_]\w*:\s*)+")


def split_compat(value):
    """Terima daftar string DTS atau satu string dengan pemisah NUL."""
    vals = []
    for quoted in re.findall(r'"([^"]*)"', value):
        for part in re.split(r"\\(?:000|0|x00)", quoted):
            part = part.strip()
            if part and part not in vals:
                vals.append(part)
    return vals


def statements(text):
    start = 0
    parts = []
    for token in TOKEN.finditer(text):
        parts.append(text[start:token.start()])
        start = token.end()
        value = token.group()
        if value.startswith('"'):
            parts.append(value)
        elif value.startswith("/"):
            parts.append(" ")
        else:
            yield LABEL.sub("", "".join(parts).strip()), value
            parts.clear()


def walk(path):
    stack = []
    nodes = []
    for value, delim in statements(Path(path).read_text(errors="replace")):
        if delim == "{":
            parent = stack[-1] if stack else None
            prefix = parent["path"].rstrip("/") if parent else ""
            node = {"path": prefix + "/" + value.lstrip("/"), "parent": parent,
                    "status": None, "compatible": []}
            stack.append(node)
            nodes.append(node)
        elif delim == "}":
            if not stack:
                raise ValueError(f"{path}: penutup node tanpa pembuka")
            stack.pop()
        elif stack:
            key, _, data = value.partition("=")
            key = key.strip()
            if key in ("compatible", "status"):
                values = split_compat(data)
                if not values:
                    raise ValueError(f"{path}: {stack[-1]['path']}: {key} tanpa string")
                stack[-1][key] = values if key == "compatible" else values[0]
    if stack:
        raise ValueError(f"{path}: node belum ditutup: {stack[-1]['path']}")

    # Resolve after parsing. A disabled bus also disables its children,
    # including children that explicitly declare status = "okay".
    rows = []
    for node in nodes:
        parent = node["parent"]
        inherited = parent["status"] if parent else "okay"
        if not node["status"] or inherited not in ("ok", "okay"):
            node["status"] = inherited
        if node["compatible"]:
            rows.append((node["path"], "|".join(node["compatible"]), node["status"]))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dts", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        for fn in args.dts:
            for path, compat, status in walk(fn):
                print(f"{path}\t{compat}\t{status}\t{fn}")
    except (OSError, ValueError) as error:
        parser.error(str(error))
