# SPDX-License-Identifier: GPL-2.0-only
"""Shared parser for layered device/SoC module list files.

Supported directives (in addition to plain module names and '#' comments):
  @include <relpath>             Include entries from a relative file path.
  -<module>                      Remove a previously included entry (by basename).
  @before <anchor> <module>      Insert <module> right before <anchor> (by basename).
  @after <anchor> <module>       Insert <module> right after <anchor> (by basename).

An insertion anchor must already exist; never silently change load order.
"""

import os
from pathlib import Path


def _read_into(path: Path, out: list[str], basename_only: bool, stack: set[Path]):
    rp = path.resolve()
    if rp in stack:
        raise RuntimeError(f"recursive @include detected: {rp}")
    stack.add(rp)
    try:
        for line, raw in enumerate(rp.read_text().splitlines(), 1):
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("@include "):
                inc = s[len("@include ") :].strip()
                _read_into(rp.parent / inc, out, basename_only, stack)
            elif s.startswith("@before ") or s.startswith("@after "):
                parts = s.split()
                if len(parts) != 3:
                    raise ValueError(f"{rp}: invalid directive: {s}")
                op, anchor, item = parts
                anchor_bn = os.path.basename(anchor)
                entry = os.path.basename(item) if basename_only else item
                idx = next(
                    (i for i, e in enumerate(out) if os.path.basename(e) == anchor_bn),
                    None,
                )
                if idx is None:
                    raise ValueError(f"{rp}:{line}: {op} anchor not found: {anchor}")
                elif op == "@before":
                    out.insert(idx, entry)
                else:
                    out.insert(idx + 1, entry)
            elif s.startswith("-"):
                drop_bn = os.path.basename(s[1:].strip())
                out[:] = [e for e in out if os.path.basename(e) != drop_bn]
            else:
                out.append(os.path.basename(s) if basename_only else s)
    finally:
        stack.remove(rp)


def read_module_list(path: str | Path, *, basename_only: bool = True) -> list[str]:
    out: list[str] = []
    _read_into(Path(path), out, basename_only, set())
    return out
