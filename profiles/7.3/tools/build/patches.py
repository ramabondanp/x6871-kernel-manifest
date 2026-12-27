#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Apply, check or remove the Single Boot patches in LAB/common."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PROFILE = Path(__file__).resolve().parents[2]


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def patch_files(folder):
    """Return the series file followed by its patches in order."""
    series = folder / "series"
    return [series] + [folder / row for row in series.read_text().splitlines()
                       if row and not row.startswith("#")]


def require_clean(repo):
    if git(repo, "diff", "--name-only") or git(repo, "ls-files", "--others", "--exclude-standard"):
        raise ValueError("Sumber common berubah")


def check(lab):
    """The staged tree must be HEAD plus the series and nothing else."""
    repo = lab / "common"
    # Build that tree from HEAD, independently of the real index.
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        for args in (["read-tree", "HEAD"], ["apply", "--cached", *series],
                     ["diff", "--cached", "--quiet", git(repo, "write-tree")]):
            subprocess.run(["git", *args], cwd=repo, env=env, check=True)
    require_clean(repo)


def apply(lab):
    repo = lab / "common"
    subprocess.run(["git", "apply", "--index", *series], check=True, cwd=repo)
    check(lab)
    (lab / ".patched-tree").write_text(git(repo, "write-tree") + "\n")


def remove(lab):
    """Only undo the exact patched tree recorded by apply."""
    repo = lab / "common"
    tree = lab / ".patched-tree"
    if tree.read_text().strip() != git(repo, "write-tree"):
        raise ValueError("Sumber common berubah")
    require_clean(repo)
    subprocess.run(["git", "restore", "--staged", "--worktree", "--source=HEAD", "."],
                   check=True, cwd=repo)
    tree.unlink()


series = patch_files(PROFILE / "patches/single-boot")[1:]

if __name__ == "__main__":
    action, folder = sys.argv[1:]
    if not series:
        sys.exit("Seri patch Single Boot kosong")
    {"apply": apply, "check": check, "remove": remove}[action](Path(folder))
