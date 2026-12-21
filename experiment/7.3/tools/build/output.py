#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Plan one reusable X6871 output under the pipeline's directory lock."""
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

PROFILE = Path(__file__).resolve().parents[2]
M4 = runpy.run_path(str(PROFILE / "tools/single-boot/m4cache.py"))


def _manifest_digest():
    # Hash manifest dengan revision common dinormalisasi agar perubahan
    # pin saja tidak mengubah kunci konfigurasi. Baris lain (remote,
    # upstream, anotasi, daftar proyek) tetap masuk hash apa adanya.
    import re
    data = (PROFILE / "local_manifest-7.3.xml").read_bytes()
    data = re.sub(rb'(name="android_kernel_common-7\.3\.git"[^>]*?revision=")[0-9a-f]{40}(")',
                  rb"\g<1>PIN\g<2>", data, flags=re.S)
    data = re.sub(rb'(revision=")[0-9a-f]{40}("[^>]*upstream="refs/heads/x6871-android18-7\.3")',
                  rb"\g<1>PIN\g<2>", data)
    return hashlib.sha256(data).hexdigest()


def base_key(ws, compiler_cache, with_pin=True):
    # Module pins are refreshed separately. Keep the same GKI for OOT edits.
    data = subprocess.check_output(
        ["bash", "-euc", 'source "$1"; mgk_base_inputs "$WS"', "base", PROFILE / "profile.env"],
        cwd=ws)
    if not with_pin:
        lines = [row for row in data.splitlines(keepends=True)
                 if b"local_manifest-7.3.xml" not in row]
        key = hashlib.sha256(b"".join(lines))
        key.update(_manifest_digest().encode())
    else:
        key = hashlib.sha256(data)
    if with_pin:
        key.update(subprocess.check_output(["git", "-C", ws / "common", "rev-parse", "HEAD"]))
    key.update(str((compiler_cache, os.getenv("GKI_ARTIFACTS", "0"))).encode())
    files = [PROFILE / "prepare-full.sh"]
    # Mode reuse masuk kunci PENUH (perubahan mode/seri harus membangun
    # ulang GKI) tetapi BUKAN kunci konfigurasi tanpa pin: ganti mode
    # saja tidak boleh membuang lab sumber utuh. Isi seri tetap masuk
    # kunci penuh pada mode reuse mana pun lewat berkas patch di bawah.
    if os.getenv("REUSE_GKI") == "1" and with_pin:
        key.update(b"m3-relink-v1")
        files.append(PROFILE / "tools/single-boot/reuse.py")
    if with_pin:
        files.extend(M4["patch_files"](PROFILE / "patches/single-boot"))
    if compiler_cache:
        files.extend(PROFILE / "tools/build" / name for name in ("cache-clang.sh", "compiler-cache.sh"))
        files.append(Path(shutil.which("ccache")).resolve(strict=True))
    for path in files:
        key.update(M4["digest"](path).encode())
    return key.hexdigest()


def check_root(root, ws):
    marker = root / ".x6871-7.3"
    identity = json.dumps([str(ws), str(root), str(PROFILE)])
    if root.is_symlink() or root.resolve() != root or not os.path.samestat(root.stat(), os.fstat(5)):
        raise ValueError("Lokasi output berubah")
    if root.stat().st_uid != os.geteuid():
        raise ValueError("Pemilik output tidak sesuai")
    if root.stat().st_mode & 0o022:
        raise ValueError("Direktori output harus privat")
    if not any(root.iterdir()):
        with marker.open("x") as stream:
            stream.write(identity)
    if marker.is_symlink() or not marker.is_file() or marker.read_text() != identity:
        raise ValueError("Gunakan direktori kosong atau output milik workspace 7.3 ini")
    for path in root.iterdir():
        if path.is_symlink() or path.is_mount():
            raise ValueError(f"Symlink atau mount di root output: {path}")
    for name in ("lab", "work", "audit"):
        path = root / name
        if path.exists() and not path.is_dir():
            raise ValueError(f"Direktori tidak valid: {path}")


def lock_existing(stack, path, directory=False):
    if path.is_symlink():
        raise ValueError(f"Symlink pada kunci: {path}")
    if path.exists():
        if not directory and not path.is_file():
            raise ValueError(f"Kunci tidak valid: {path}")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | (os.O_DIRECTORY if directory else 0))
        stack.callback(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def matches(path, key):
    return not path.is_symlink() and path.is_file() and path.read_text().strip() == key


def reusable_work(ws, lab, work):
    receipt = work / ".m4-cache.json"
    if receipt.is_symlink() or not receipt.is_file() or (work / ".m4-inputs").exists():
        return False
    try:
        previous = json.loads(receipt.read_text())
        saved = previous["inputs"]
    except (ValueError, KeyError, TypeError):
        return False
    # Never turn a dirty source/toolchain error into permission to discard it.
    return saved == M4["inputs"](ws, lab, work)


def discard(path):
    if path.exists():
        print(f"[out] Bersihkan {path}", file=sys.stderr)
        shutil.rmtree(path)


def prepare(root, ws, compiler_cache, clean, source_only):
    check_root(root, ws)
    lab, work, audit = (root / name for name in ("lab", "work", "audit"))
    key = base_key(ws, compiler_cache)
    # Pin common berubah kecil (mis. modul baru) tidak harus membuang lab:
    # konfigurasi yang sama + lab utuh cukup untuk refresh inkremental di
    # refresh-full-modules.sh, yang memverifikasi pin dan hash lab. Reset
    # penuh hanya untuk --clean, perubahan konfigurasi/toolchain/seri M4
    # (tercakup base_key tanpa pin), atau lab yang tidak lengkap.
    config_key = base_key(ws, compiler_cache, with_pin=False)
    with ExitStack() as stack:
        lock_existing(stack, root / "lab.pipeline.lock")
        lock_existing(stack, work, directory=True)
        lock_existing(stack, lab / ".full.lock")
        ready = matches(lab / ".m3-ready", key)
        config_ready = matches(lab / ".m3-config", config_key)
        source = matches(lab / ".source-ready", key)
        config_source = matches(lab / ".source-config", config_key)
        pins = lab / "full.lock"
        same_pins = pins.is_file() and pins.read_bytes() == (PROFILE / "full.lock").read_bytes()
        lab_usable = ((ready or config_ready) and lab.is_dir()
                      and (lab / "common/.git").exists() and not (lab / "common").is_symlink())
        reset = clean or not (lab_usable or config_source)
        if source_only and not reset and same_pins and (ready or config_ready):
            return key
        reset_work = reset or not ready or (work.exists() and not reusable_work(ws, lab, work))
        # Promote only a successful audit. A failed retry never becomes a baseline.
        stg = audit / "candidate.stg"
        verified = audit / ".verified"
        if verified.is_file() and stg.is_file() and not stg.is_symlink():
            if not matches(verified, M4["digest"](stg)):
                raise ValueError("STG terakhir berubah, periksa audit sebelum melanjutkan")
            stg.replace(root / "previous.stg")
            verified.replace(root / "previous.verified")
        prev_stg = root / "previous.stg"
        prev_verified = root / "previous.verified"
        if prev_stg.is_file() and prev_verified.is_file():
            if not matches(prev_verified, M4["digest"](prev_stg)):
                raise ValueError("STG terakhir berubah, periksa audit sebelum melanjutkan")
        discard(audit)
        if reset_work:
            discard(work)
        if reset:
            discard(lab)
        elif not ready and config_ready:
            # Konfigurasi sama, kunci penuh berubah (pin/seri/mode):
            # lab sumber dipakai, tetapi GKI wajib dibangun ulang.
            (lab / ".gki-stale").write_text(key + "\n")
    return key


if __name__ == "__main__":
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "mark-config":
            root = Path(sys.argv[2])
            cache_flag = len(sys.argv) > 3 and sys.argv[3] == "1"
            lab = root / "lab"
            if lab.is_dir():
                cfg = base_key(Path.cwd(), cache_flag, with_pin=False)
                full = base_key(Path.cwd(), cache_flag)
                mode = sys.argv[4] if len(sys.argv) > 4 else "full"
                if mode == "source":
                    (lab / ".source-config").write_text(cfg + "\n")
                    (lab / ".source-ready").write_text(full + "\n")
                else:
                    (lab / ".m3-config").write_text(cfg + "\n")
                    (lab / ".m3-ready").write_text(full + "\n")
            sys.exit(0)
        out, cache, clean, source = sys.argv[1:]
        print(prepare(Path(out), Path.cwd(), cache == "1", clean == "1", source == "1"))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Output 7.3: {exc}")
