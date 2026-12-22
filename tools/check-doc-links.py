#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Periksa tautan relatif, heading Markdown dan kelengkapan indeks docs/README.md."""

from functools import lru_cache
import html
from pathlib import Path
import re
import sys
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
# A label can wrap across lines, but cannot span a paragraph break.
LINK = re.compile(
    r"!?\[[^\[\]\n]*(?:\n(?![ \t]*\n)[^\[\]\n]*)*\]"
    r'\(([^)\s]+)(?:[ \t]+"[^"\n]*")?\)'
)
SCHEMES = ("http://", "https://", "mailto:", "tel:", "data:")


def strip_blocks(text):
    """Kosongkan blok kode dan komentar tanpa menggeser baris."""
    def blank(match):
        return "\n" * match.group(0).count("\n")

    text = re.sub(r"```.*?```|~~~.*?~~~", blank, text, flags=re.S)
    text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    return text


def strip_non_links(text):
    text = strip_blocks(text)
    return re.sub(r"`[^`\n]*`", " ", text)


def links(path):
    text = strip_non_links(path.read_text(encoding="utf-8"))
    number, offset = 1, 0
    for match in LINK.finditer(text):
        number += text.count("\n", offset, match.start())
        offset = match.start()
        yield number, match.group(1).strip().strip("<>")


def target(path, destination):
    if destination.startswith(SCHEMES) or destination.startswith("#"):
        return None
    path_part = urllib.parse.unquote(destination.split("#", 1)[0])
    if not path_part:
        return None
    base = ROOT if path_part.startswith("/") else path.parent
    return (base / path_part.lstrip("/")).resolve()


def atx_headings(path):
    """Yield level, title and base slug before numbering duplicates."""
    text = strip_blocks(path.read_text(encoding="utf-8"))
    for marker, title in re.findall(r"^ {0,3}(#{1,6})[ \t]+(.+)$", text, re.M):
        # Keep inline code and visible link labels, not link destinations.
        title = LINK.sub(lambda m: m.group().split("](")[0], title)
        title = re.sub(r"\s+#+$", "", title.strip())
        slug = re.sub(r"[^\w -]", "", html.unescape(title).lower()).replace(" ", "-")
        yield len(marker), title, slug


@lru_cache(maxsize=None)
def headings(path):
    """GitHub-style IDs for the ATX headings used in the docs."""
    ids = set()
    for _, _, slug in atx_headings(path):
        anchor = slug
        suffix = 0
        while anchor in ids:
            suffix += 1
            anchor = f"{slug}-{suffix}"
        ids.add(anchor)
    return ids


def valid_link(path, destination):
    """Return None for external links and True/False for local targets."""
    resolved = path if destination.startswith("#") else target(path, destination)
    if resolved is None:
        return None
    if not resolved.exists():
        return False
    fragment = urllib.parse.unquote(destination.partition("#")[2])
    if fragment and resolved.is_file() and resolved.suffix.lower() == ".md":
        return fragment in headings(resolved)
    return True


def active(path):
    rel = path.relative_to(ROOT)
    return rel.parts[:2] != ("docs", "archive")


def main():
    markdown = sorted(p for p in ROOT.rglob("*.md") if ".git" not in p.parts)
    headings.cache_clear()
    broken = []
    checked = 0
    for path in markdown:
        for number, destination in links(path):
            valid = valid_link(path, destination)
            if valid is None:
                continue
            checked += 1
            if not valid:
                broken.append(f"{path.relative_to(ROOT)}:{number}: {destination}")

    index = ROOT / "docs/README.md"
    indexed = {resolved for _, raw in links(index)
               if (resolved := target(index, raw)) is not None}
    docs = [p for p in markdown if index.parent in p.parents and p != index and active(p)]
    missing = [f"{p.relative_to(ROOT)}" for p in docs if p.resolve() not in indexed]

    archived = sum(not active(p) for p in markdown)
    print(f"Dokumen aktif: {len(markdown) - archived}, arsip: {archived}")
    print(f"Tautan lokal diperiksa: {checked}")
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
    print("OK: tautan lokal dokumen aktif dan arsip valid, indeks dokumen aktif lengkap.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
