#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the new linear patch series in an X6871 Android common fork."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

SIGN = "Signed-off-by: Rama Bondan Prakoso <ramanarubp@gmail.com>"
PREFIX = r"((?:BACKPORT: )?FROM(?:GIT|LIST)|UPSTREAM|BACKPORT|ANDROID): (\S.*)"
ORIGIN = r"^\(cherry picked from commit ([0-9a-f]{40})(?:\s+(\S+)\s+(\S+))?\)$"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def patch_id(data):
    rows = subprocess.check_output(["git", "patch-id", "--stable"], input=data).splitlines()
    if len(rows) != 1:
        raise ValueError("expected one nonempty patch")
    return rows[0].split()[0]


def inspect(message, author, seen):
    title, _, body = message.partition("\n")
    match = re.fullmatch(PREFIX, title)
    if not match or re.fullmatch(PREFIX, match[2]):
        raise ValueError("invalid ACK prefix")
    kind = match[1]
    footer = body.strip().split("\n\n")[-1]
    lines = footer.splitlines()
    ids = re.findall(r"^Change-Id:.*$", body, re.M)
    if (len(ids) != 1 or ids[0] not in lines or ids[0] in seen
            or not re.fullmatch("Change-Id: I[0-9a-f]{40}", ids[0])):
        raise ValueError("missing, invalid or duplicate Change-Id")

    if body.splitlines().count(SIGN) != 1 or SIGN not in lines:
        raise ValueError("expected exactly one local sign-off")
    if f"Signed-off-by: {author}" not in body.splitlines():
        raise ValueError("author sign-off missing")
    seen.add(ids[0])
    picks = list(re.finditer(ORIGIN, body, re.M))
    if kind.endswith("FROMLIST"):
        if not re.search(r"^Link: https://lore\.kernel\.org/\S+", body, re.M):
            raise ValueError("missing lore link")
        if not re.search(r"^Bug: [0-9]+$", footer, re.M):
            raise ValueError("missing Android bug")
    if kind == "ANDROID" or kind.endswith("FROMLIST"):
        return None
    if len(picks) != 1:
        raise ValueError("expected one full cherry-pick origin")
    pick = picks[0]
    if kind.endswith("FROMGIT") != bool(pick[2]):
        raise ValueError("FROMGIT requires repository and branch")
    if kind.startswith("BACKPORT"):
        if not re.match(r"\s*\[[^\]]+\]", body[pick.end():]):
            raise ValueError("explain adaptations below the origin")
        return None
    return pick[1]


def check(repo, base, tip, sources):
    git(repo, "merge-base", "--is-ancestor", base, tip)
    commits = git(repo, "rev-list", "--reverse", "--no-merges", f"{base}..{tip}").split()
    if not commits:
        raise ValueError("empty series")
    seen = set()
    for rev in commits:
        sha = rev.decode()
        print(sha[:12], flush=True)
        author, message = git(repo, "show", "-s", "--format=%an <%ae>%n%B", sha).decode().split("\n", 1)
        origin = inspect(message, author, seen)
        if origin:
            if sources:
                source = (sources / (origin + ".patch")).read_bytes()
                if not source.startswith(b"From " + origin.encode() + b" "):
                    raise ValueError("wrong source SHA in format-patch")
            else:
                source = git(repo, "show", "--format=", origin)
            if patch_id(source) != patch_id(git(repo, "show", "--format=", sha)):
                raise ValueError("patch-id mismatch, review BACKPORT classification")
    print(f"ACK metadata OK ({len(commits)} commits)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("base")
    parser.add_argument("tip", nargs="?", default="HEAD")
    parser.add_argument("--sources", type=Path, help="trusted upstream <full-sha>.patch files")
    args = parser.parse_args()
    try:
        check(args.repo, args.base, args.tip, args.sources)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"ACK: {exc}")
