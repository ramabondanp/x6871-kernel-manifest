#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Portable Git objects for the pinned 7.3 workspace. Never archive a worktree."""

import argparse
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

manifest = runpy.run_path(str(Path(__file__).with_name("verify-manifest.py")))
ORIGINS = {"aosp": "https://android.googlesource.com",
           "alps": "https://github.com/ramabondanp",
           "moto": "https://github.com/MotorolaMobilityLLC"}


def git(repo, *args, **kwargs):
    return subprocess.run(["git", "--no-replace-objects", "-C", repo, *args],
                          check=True, **kwargs)


def export_pack(repo, revision, dest):
    # A single commit and all its trees, even for a sparse checkout. No parents,
    # alternates, remotes, Git hooks, private keys or local build products.
    objects = git(repo, "rev-list", "--objects", "--no-object-names", "--no-walk",
                  revision, stdout=subprocess.PIPE).stdout
    with dest.open("xb") as stream:
        git(repo, "pack-objects", "--stdout", "--window=0", "--threads=1",
            input=objects, stdout=stream)


def mirror(pack, project, dest):
    revision = project["revision"]
    ref = project["upstream"]
    if not ref.startswith("refs/heads/") or not pack.is_file() or pack.is_symlink():
        raise ValueError(f"Snapshot tidak lengkap untuk {project['name']}")
    git(dest.parent, "init", "-q", "--bare", "--template=", dest)
    (dest / "shallow").write_text(revision + "\n")
    # Index the read-only pack locally without copying gigabytes into TMPDIR.
    link = dest / "objects/pack" / f"pack-{revision}.pack"
    link.symlink_to(pack.absolute())
    git(dest, "index-pack", "--threads=1", link, stdout=subprocess.DEVNULL)
    git(dest, "update-ref", ref, revision)
    git(dest, "symbolic-ref", "HEAD", ref)
    git(dest, "fsck", "--connectivity-only", "--no-dangling")


def sync(pins, folder, jobs):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        env = os.environ.copy()
        count = int(env.get("GIT_CONFIG_COUNT", "0"))
        for project in pins.values():
            remote = project["remote"]
            dest = root / remote / project["name"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            mirror(folder / (project["revision"] + ".pack"), project, dest)
        # Only the fetch subprocess sees these rewrites. Keep original remotes
        # for subsequent module refreshes, and never fall back on a broken pack.
        for key, value in [(f"url.{(root / r).as_uri()}/.insteadOf", url + "/")
                           for r, url in ORIGINS.items()] + [("fetch.fsckObjects", "true")]:
            env[f"GIT_CONFIG_KEY_{count}"] = key
            env[f"GIT_CONFIG_VALUE_{count}"] = value
            count += 1
        env["GIT_CONFIG_COUNT"] = str(count)
        subprocess.run(["repo", "sync", "-n", "-c", "-j", jobs, "--no-manifest-update",
                        "--no-clone-bundle", "--no-tags", "--fail-fast"], env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["save", "fetch"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    ws = Path.cwd()
    pins = manifest["pinned_projects"](ws)
    if args.mode == "fetch":
        sync(pins, args.folder, os.environ.get("JOBS", "2"))
        return
    manifest["verify"](ws, full=True)
    folder = args.folder.resolve()
    if folder.is_relative_to(ws):
        raise ValueError("Pisahkan snapshot dari workspace")
    folder.mkdir(mode=0o700)
    for path, project in pins.items():
        revision = project["revision"]
        print(path, revision, flush=True)
        export_pack(ws / path, revision, folder / (revision + ".pack"))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Snapshot 7.3 gagal: {exc}")
