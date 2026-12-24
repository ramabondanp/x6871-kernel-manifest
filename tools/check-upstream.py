#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Audit the upstream inventory against local common and Linux history."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/7.3/UPSTREAM.md"
MANIFEST = ROOT / "experiment/7.3/local_manifest-7.3.xml"
SHA = r"[0-9a-f]{40}"
RELEASE = r"v[0-9]+\.[0-9]+"
STATUS = {"Active", "Superseded", "Reverted", "Merged in LTS"}
LINUX = "https://github.com/torvalds/linux/commit/"
COMMON = "https://github.com/ramabondanp/android_kernel_common-7.3/commit/"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args],
                                   text=True, errors="replace").strip()


def resolve(repo, ref):
    return git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def span(repo, start, end):
    a, b = resolve(repo, start), resolve(repo, end)
    if a == b or git(repo, "merge-base", a, b) != a:
        raise ValueError(f"Rentang tidak valid atau riwayat terpotong: {start}..{end}")
    if git(repo, "rev-parse", "--is-shallow-repository") == "true":
        shallow = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-path", "shallow"))
        if set(shallow.read_text().splitlines()).intersection(
                git(repo, "rev-list", f"{a}..{b}").splitlines()):
            raise ValueError(f"Riwayat terpotong: {start}..{end}")
    return f"{a}..{b}"


def patch_ids(repo, revisions):
    # Stream diffs to keep memory bounded across a large LTS update.
    cmd = ["git", "-C", repo, "log", "--no-merges", "--no-renames", "--no-ext-diff",
           "--no-textconv", "--no-color", "--format=commit %H", "-p", revisions]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as diff:
        result = subprocess.check_output(["git", "patch-id", "--stable"],
                                         stdin=diff.stdout, text=True)
        if diff.wait():
            raise ValueError(f"Gagal membaca diff {revisions}")
    return {sha: pid for pid, sha in map(str.split, result.splitlines())}


def link(cell, prefix):
    match = re.fullmatch(r"\[`([0-9a-f]{12})`\]\(" + re.escape(prefix) + "(" + SHA + r")\)", cell)
    if not match or not match[2].startswith(match[1]):
        raise ValueError(f"Tautan SHA tidak valid: {cell}")
    return match[2]


def inventory(path):
    rows = {}
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.startswith("|") or not (LINUX in line or COMMON in line):
            continue
        cols = [v.strip() for v in line.strip("|").split("|")]
        if len(cols) == 6 and cols[0]:
            cols.pop(0)
        if len(cols) != 5:
            raise ValueError(f"Format tabel baris {number}")
        src, dst, title, tag, status = cols
        upstream, fork = link(src, LINUX), link(dst, COMMON)
        if status not in STATUS or not re.fullmatch(RELEASE + "|mainline", tag):
            raise ValueError(f"Status atau rilis baris {number}")
        if fork in rows:
            raise ValueError(f"Duplikat SHA fork {fork}")
        rows[fork] = upstream, title, tag, status
    if not rows:
        raise ValueError("Daftar upstream kosong")
    return rows


def audit(args):
    if args.next_release and not re.fullmatch(RELEASE, args.next_release):
        raise ValueError("--next-release tidak valid")
    head = args.head or ET.parse(MANIFEST).find("./project[@path='common']").attrib["revision"]
    fork = span(args.common, args.base, head)
    lts = span(args.common, args.lts_from, args.base)
    rows = inventory(args.doc)
    changes = patch_ids(args.common, fork)
    in_lts = defaultdict(list)
    for sha, pid in patch_ids(args.common, lts).items():
        in_lts[pid].append(sha)
    issues = []
    sources, seen, tags = {}, {}, Counter()
    commits = git(args.common, "rev-list", "--reverse", fork).splitlines()
    active = set()
    for sha in commits:
        msg = git(args.common, "log", "-1", "--format=%B", sha)
        title = msg.splitlines()[0]
        if not re.match(r"^(UPSTREAM|BACKPORT): ", title) or title.startswith(
                ("BACKPORT: FROMLIST:", "BACKPORT: FROMGIT:")):
            continue
        status = rows[sha][3] if sha in rows else "Active"
        if status == "Active":
            active.add(sha)
        trailer = re.findall(r"^\(cherry picked from commit (" + SHA + r")\)$", msg, re.M)
        if len(trailer) != 1 or msg.count("(cherry picked from commit") != 1:
            issues.append(f"{sha}: trailer cherry-pick tidak valid")
            continue
        source = trailer[0]
        if sha not in rows:
            issues.append(f"Belum tercatat: {sha} {title}")
        else:
            recorded, subject, _, _ = rows[sha]
            if source != recorded or title.split(": ", 1)[1] != subject:
                issues.append(f"{sha}: trailer atau subjek berbeda dari tabel")
        if status != "Active":
            continue
        if source in sources:
            issues.append(f"Duplikat upstream {source}: {sha} dan {sources[source]}")
        sources[source] = sha
        if sha not in changes:
            issues.append(f"{sha}: patch-id tidak tersedia")
            continue
        pid = changes[sha]
        if pid in seen:
            issues.append(f"Duplikat patch: {sha} dan {seen[pid]}")
        seen[pid] = sha
        for other in in_lts.get(pid, []):
            issues.append(f"Kandidat sudah masuk LTS: {sha} cocok dengan {other}")

    if not active:
        issues.append("Tidak ada patch aktif untuk diperiksa")
    for sha, (source, title, tag, status) in rows.items():
        if status != "Active":
            continue
        if sha not in active:
            issues.append(f"SHA fork tidak aktif atau berubah setelah rebase: {sha}")
        if git(args.linux, "log", "-1", "--format=%H %s", source) != f"{source} {title}":
            issues.append(f"SHA atau subjek Linux berbeda: {source}")
        releases = git(args.linux, "tag", "--contains", source, "--sort=version:refname")
        first = next((v for v in releases.splitlines() if re.fullmatch(RELEASE, v)), None)
        if not first:
            tip = resolve(args.linux, args.linux_tip)
            if git(args.linux, "merge-base", source, tip) != source:
                issues.append(f"{source}: tidak ada dalam riwayat {args.linux_tip}")
        found = first or args.next_release or "mainline"
        tags[found] += 1
        if found != tag:
            issues.append(f"{source}: tabel {tag}, riwayat lokal {found}")
    print(f"Fork {fork}, LTS {lts}")
    print(f"{len(active)} patch aktif, {len(in_lts)} patch-id LTS unik, tag lokal {dict(tags)}")
    for issue in issues:
        print(issue, file=sys.stderr)
    return int(bool(issues))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("common", "linux", "base", "lts-from"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--doc", type=Path, default=DOC)
    parser.add_argument("--head", help="Ujung fork, bawaan pin manifest 7.3")
    parser.add_argument("--linux-tip", default="HEAD")
    parser.add_argument("--next-release",
                        help="Rilis untuk commit yang belum memiliki tag, mis. v7.5")
    try:
        return audit(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Audit tidak lengkap: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
