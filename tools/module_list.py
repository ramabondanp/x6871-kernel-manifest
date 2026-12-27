# SPDX-License-Identifier: GPL-2.0-only
"""Shared staging, dependency and layered device/SoC module list helpers.

Supported directives (in addition to plain module names and '#' comments):
  @include <relpath>             Include entries from a relative file path.
  -<module>                      Remove a previously included entry (by basename).
  @before <anchor> <module>      Insert <module> right before <anchor> (by basename).
  @after <anchor> <module>       Insert <module> right after <anchor> (by basename).

An insertion anchor must already exist; never silently change load order.
"""

import os
from pathlib import Path
import sys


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


def index_modules(staging: str | Path) -> dict[str, Path]:
    """Index a release directory. Prefer kernel/ over extra/ for mtk-socinfo.ko."""
    root = Path(staging)
    candidates: dict[str, list[Path]] = {}

    def fail(error):
        raise error

    for directory, _, files in os.walk(root, onerror=fail):
        for name in files:
            if name.endswith(".ko"):
                candidates.setdefault(name, []).append(Path(directory) / name)
    index = {}
    for name, paths in candidates.items():
        if len(paths) > 1:
            # The workspace or a vendor path under extra/ can itself contain kernel/.
            paths = [p for p in paths if p.relative_to(root).parts[0] == "kernel"] or paths
            if len(paths) > 1:
                raise ValueError(f"ambiguous module {name}: {', '.join(map(str, sorted(paths)))}")
        index[name] = paths[0]
    return index


def read_depmod(path: Path, modules: list[str], prefix: str) -> tuple[dict[str, list[str]], list[str]]:
    """Check depmod coverage before flattening paths for the target partition."""
    expected = set(modules)
    deps = {}
    lines = []
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        left, sep, right = line.partition(":")
        name = os.path.basename(left.strip())
        if not sep or name not in expected or name in deps:
            raise ValueError(f"{path}:{number}: invalid or duplicate entry: {line}")
        deps[name] = [os.path.basename(item) for item in right.split()]
        for dep in deps[name]:
            if dep not in expected:
                raise ValueError(f"{path}:{number}: {name} depends on missing {dep}")
        lines.append(f"{prefix}/{name}:" + "".join(f" {prefix}/{dep}" for dep in deps[name]))
    missing = expected - deps.keys()
    if missing:
        raise ValueError(f"{path}: missing entries for {', '.join(sorted(missing))}")
    return deps, lines


if __name__ == "__main__":
    # Print each list after its includes. Paths are left out so copies compare equal.
    for arg in sys.argv[1:]:
        print("--", *read_module_list(arg), sep="\n")
