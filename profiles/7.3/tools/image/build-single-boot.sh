#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Kemas initramfs dan modul ke kernel, lalu periksa hasilnya. Jalankan dari ws.
set -euo pipefail
umask 077
source "$(dirname "$0")/../common.sh"
[[ $# == 2 ]] || die "Pemakaian: build-single-boot.sh LAB WORK"
lab=$(realpath "$1")
[[ ! -L $2 ]] || die "Direktori work tidak boleh berupa symlink"
work=$(realpath -m "$2")
[[ $work != "$WS/"* && $work != "$lab/"* && $work != "$ROOT/"* ]] || die "Pisahkan work dari sumber"
[[ ! -e "$lab/common/gki/aarch64/abi.stg" ]] || die "Tinjau ABI resmi pada pin ini"
mode=cold
if [[ -e $work ]]; then
    [[ -f "$work/.cache.json" ]] || die "Gunakan work baru atau cache yang lengkap"
    mode=warm
else
    mkdir "$work"
fi
exec 7<"$work"
flock -n 7 || die "Direktori work sedang digunakan"
exec 8>>"$lab/.full.lock"
flock 8
verify_lab "$lab"
timed_step modules.verify python3 -B "$PROFILE/tools/verify/modules.py" "$lab"
(cd "$lab" && sha256sum -c evidence/SHA256SUMS)
cache=(python3 -B "$PROFILE/tools/image/cache.py")
timed_step image.cache-check "${cache[@]}" "$mode" "$lab" "$work"
if [[ $mode == cold ]]; then
    timed_step image.base "$PROFILE/tools/image/relink.sh" "$lab" "$work" base
else
    echo "[image] Pakai ulang kernel dan pemicu loader"
fi
timed_step image.finish "$PROFILE/tools/image/finish.sh" "$lab" "$work"
timed_step image.cache-save "${cache[@]}" save "$lab" "$work"
