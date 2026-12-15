#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Periksa tautan relatif dokumen aktif dan kelengkapan indeks docs/README.md."""

from pathlib import Path
import re
import sys
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SCHEMES = ("http://", "https://", "mailto:", "tel:", "data:")


def strip_non_links(text):
    """Kosongkan blok kode, inline code, dan komentar tanpa menggeser baris."""
    def blank(match):
        return "\n" * match.group(0).count("\n")

    text = re.sub(r"```.*?```|~~~.*?~~~", blank, text, flags=re.S)
    text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    return re.sub(r"`[^`\n]*`", " ", text)


def links(path):
    text = strip_non_links(path.read_text(encoding="utf-8"))
    for number, line in enumerate(text.splitlines(), 1):
        for match in LINK.finditer(line):
            yield number, match.group(1).strip().strip("<>")


def target(path, destination):
    if destination.startswith(SCHEMES) or destination.startswith("#"):
        return None
    path_part = urllib.parse.unquote(destination.split("#", 1)[0])
    if not path_part:
        return None
    base = ROOT if path_part.startswith("/") else path.parent
    return (base / path_part.lstrip("/")).resolve()


def active(path):
    rel = path.relative_to(ROOT)
    return rel.parts[:2] != ("docs", "archive")


def main():
    markdown = sorted(p for p in ROOT.rglob("*.md")
                      if ".git" not in p.parts and active(p))
    broken = []
    checked = 0
    for path in markdown:
        for number, destination in links(path):
            resolved = target(path, destination)
            if resolved is None:
                continue
            checked += 1
            if not resolved.exists():
                broken.append(f"{path.relative_to(ROOT)}:{number}: {destination}")

    index = ROOT / "docs/README.md"
    indexed = {resolved for _, raw in links(index)
               if (resolved := target(index, raw)) is not None}
    docs = sorted(p for p in (ROOT / "docs").rglob("*.md")
                  if active(p) and p != index)
    missing = [f"{p.relative_to(ROOT)}" for p in docs if p.resolve() not in indexed]

    print(f"Dokumen aktif: {len(markdown)}; tautan relatif diperiksa: {checked}")
    print(f"Indeks docs/README.md: {len(docs) - len(missing)}/{len(docs)} dokumen aktif")
    if broken:
        print("Tautan rusak:")
        for item in broken:
            print(f"  {item}")
    if missing:
        print("Dokumen aktif belum tercantum di docs/README.md:")
        for item in missing:
            print(f"  {item}")
    if broken or missing:
        return 1
    print("OK: tautan dokumen aktif valid dan indeks lengkap.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
