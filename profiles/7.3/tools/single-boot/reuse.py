#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Isolated Single Boot pilot. Never build in Kleaf's object cache."""
import hashlib
import json
import os
import re
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

PROFILE = Path(__file__).resolve().parents[2]
cache = runpy.run_path(str(PROFILE / "tools/single-boot/m4cache.py"))
digest = cache["digest"]
series = cache["patch_files"](PROFILE / "patches/single-boot")[1:]
FORMAT = "m3-relink-v1"
FRAGMENT = "CONFIG_SINGLE_BOOT_LOADER=y\n"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source(lab, prepare=False):
    repo = lab / "common"
    fragment = lab / "single_boot"
    require(series and not fragment.is_symlink(), "Sumber pilot tidak valid")
    if prepare:
        subprocess.run(["git", "apply", "--index", "--check", *series], check=True, cwd=repo)
        fragment.mkdir()
        (fragment / "BUILD.bazel").write_text('exports_files(["loader.config"])\n')
        (fragment / "loader.config").write_text(FRAGMENT)
        subprocess.run(["git", "apply", "--index", *series], check=True, cwd=repo)
    require((fragment / "BUILD.bazel").read_text() == 'exports_files(["loader.config"])\n'
            and (fragment / "loader.config").read_text() == FRAGMENT, "Fragmen M3 berubah")
    # Verify the staged tree from HEAD, independently of the real index.
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        for args in (["read-tree", "HEAD"], ["apply", "--cached", *series],
                     ["diff", "--cached", "--quiet", cache["git"](repo, "write-tree")]):
            subprocess.run(["git", *args], cwd=repo, env=env, check=True)
    require(not cache["git"](repo, "diff", "--name-only") and
            not cache["git"](repo, "ls-files", "--others", "--exclude-standard"),
            "Sumber pilot M3 berubah")
    if prepare:
        (lab / ".pilot-tree").write_text(cache["git"](repo, "write-tree") + "\n")


def detach(lab):
    """Only undo the exact staged pilot recorded by prepare."""
    repo = lab / "common"
    fragment = lab / "single_boot"
    tree = lab / ".pilot-tree"
    require(not fragment.is_symlink() and
            tree.read_text().strip() == cache["git"](repo, "write-tree") and
            not cache["git"](repo, "diff", "--name-only") and
            not cache["git"](repo, "ls-files", "--others", "--exclude-standard"),
            "Sumber pilot M3 berubah")
    subprocess.run(["git", "restore", "--staged", "--worktree", "--source=HEAD", "."],
                   check=True, cwd=repo)
    (fragment / "BUILD.bazel").unlink()
    (fragment / "loader.config").unlink()
    fragment.rmdir()
    tree.unlink()


def object_digest(root):
    # Bind relocatable inputs and build commands, including Rust and libraries.
    h = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.suffix in (".a", ".o", ".cmd", ".ko", ".rlib", ".rmeta") and path.name != "vmlinux.o":
            require(not path.is_symlink(), f"Symlink objek M3 {path}")
            h.update(f"{path.relative_to(root)}\0{digest(path)}\0".encode())
    return h.hexdigest()


def baseline(lab):
    gki = lab / "bazel-bin/common/kernel_aarch64"
    return [lab / "gki/m1/modules-production.txt", lab / "gki/m1/SHA256SUMS",
            *(gki / name for name in ("kernel_aarch64_dot_config", "include/config/kernel.release",
                                      "signing_key.x509", "Module.symvers", "vmlinux.symvers"))]


def evidence(lab):
    gki = lab / "bazel-bin/common/kernel_aarch64"
    base = lab / "gki/cache/last_build/common"
    require(base.resolve().is_relative_to((lab / "gki/cache").resolve()) and
            not (base.parent / ".kleaf_dirty").exists(), "Cache Kleaf tidak valid")
    config = (gki / "kernel_aarch64_dot_config").read_text().splitlines()
    for opt in ("SINGLE_BOOT_LOADER", "BLK_DEV_INITRD", "RD_ZSTD", "PAGE_SIZE_4KB",
                "CFI", "MODULE_SIG", "MODVERSIONS"):
        require(f"CONFIG_{opt}=y" in config, opt)
    require("CONFIG_INITRAMFS_FORCE=y" not in config and 'CONFIG_INITRAMFS_SOURCE=""' in config
            and "CONFIG_LTO_CLANG_THIN_DIST=y" not in config, "Konfigurasi relink tidak didukung")
    for local, exported in ((".config", "kernel_aarch64_dot_config"),
                            ("certs/signing_key.x509", "signing_key.x509"),
                            ("include/config/kernel.release", "include/config/kernel.release")):
        require(digest(base / local) == digest(gki / exported), f"Cache berbeda untuk {local}")
    inventory = lab / "gki/m1/modules-production.txt"
    modules = inventory.read_text().splitlines()
    require(modules and len(modules) == len(set(modules)), "Inventaris GKI tidak valid")
    files = [*baseline(lab), gki.parent / "kernel_aarch64_env.sh", *(gki / name for name in modules)]
    return dict(format=FORMAT, tree=cache["git"](lab / "common", "write-tree"),
                files={str(path.relative_to(lab)): digest(path) for path in files},
                objects=object_digest(base))


def trace(work):
    commands = []
    for line in (work / "relink.log").read_text(errors="replace").splitlines():
        match = re.match(r"^(?:# |  )(CC|AS|RUSTC|LD)\s+(\S+)", line)
        if not match:
            continue
        tool, target = match.groups()
        commands.append((tool, target))
        if tool != "LD":
            require((tool, target) in {("AS", "usr/initramfs_data.o"),
                                       ("CC", "init/version-timestamp.o"),
                                       ("CC", ".vmlinux.export.o")}
                    or (tool == "AS" and re.fullmatch(r"\.tmp_vmlinux[0-9]+\.kallsyms\.o", target)),
                    f"Kompilasi inti saat relink: {tool} {target}")
    require(("AS", "usr/initramfs_data.o") in commands and ("LD", "vmlinux.o") in commands
            and ("LD", "vmlinux.unstripped") in commands, "Log relink tidak lengkap")
    print("[M4] " + " ".join(f"{tool}={sum(k == tool for k, _ in commands)}"
                              for tool in ("CC", "AS", "RUSTC", "LD")))


def snapshot(lab):
    data = evidence(lab)
    dest = lab / "gki/m1/relink.json"
    saved = dest.parent / "baseline"
    saved.mkdir()
    for path in baseline(lab):
        shutil.copyfile(path, saved / path.name)
        (saved / path.name).chmod(0o400)
    # Record actual Kbuild commands without enabling Bazel shell xtrace.
    base = lab / "gki/cache/last_build/common"
    with (dest.parent / "commands.log").open("wb") as log:
        for path in sorted(base.rglob("*.cmd")):
            if not path.is_symlink():
                with path.open("rb") as stream:
                    line = stream.readline()
                    if line.startswith(b"savedcmd_"):
                        log.write(line)

    with dest.with_suffix(".new").open("x") as stream:
        json.dump(data, stream, sort_keys=True)
    dest.with_suffix(".new").replace(dest)


def verify(lab):
    record = lab / "gki/m1/relink.json"
    for path in baseline(lab):
        saved = record.parent / "baseline" / path.name
        require(not saved.is_symlink() and not saved.samefile(path) and digest(saved) == digest(path),
                f"Salinan bukti M3 berubah: {path.name}")
    require(not record.is_symlink() and json.loads(record.read_text()) == evidence(lab),
            "Bukti M3 berubah, gunakan --clean")


def isolate(base, out):
    # Copy regular files only. In particular, never follow source/tool links
    # or carry a signing key into the private relink tree.
    def skip(folder, names):
        return [name for name in names if (Path(folder) / name).is_symlink()
                or name.endswith((".pem", ".key", ".ko"))
                or name in ("vmlinux", "vmlinux.o", "vmlinux.unstripped", "Image", "Image.lz4",
                            "Module.symvers", "vmlinux.symvers")]
    # Pipeline sudah membuat work/out kosong sebelum relink; terima
    # direktori kosong itu, bukan hanya jalur yang belum ada. Isi apa
    # pun di sana berarti sisa build lain dan harus ditolak.
    require(not out.is_symlink() and (not out.exists() or
                                      (out.is_dir() and not any(out.iterdir()))),
            "Gunakan output relink baru")
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(base, out, ignore=skip, dirs_exist_ok=True)
    with (out / "vmlinux.a").open("rb") as archive:
        require(archive.read(8) == b"!<thin>\n", "vmlinux.a bukan thin archive")
    names = subprocess.check_output(["llvm-ar", "t", "vmlinux.a"], cwd=out, text=True).splitlines()
    require("usr/initramfs_data.o" in names and all(
        not Path(n).is_absolute() and ".." not in Path(n).parts and (out / n).is_file()
        for n in names), "Referensi vmlinux.a tidak lokal")


if __name__ == "__main__":
    action, folder, *args = sys.argv[1:]
    lab = Path(folder)
    if action == "prepare":
        source(lab, True)
    elif action == "source":
        source(lab)
    elif action == "detach":
        detach(lab)
    elif action == "trace":
        trace(lab)
    elif action == "snapshot":
        snapshot(lab)
    elif action == "verify":
        verify(lab)
    elif action == "copy":
        verify(lab)
        isolate(lab / "gki/cache/last_build/common", Path(args[0]))
    else:
        sys.exit("Tahap relink tidak dikenal")
