#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Kemas initramfs dan modul ke kernel, lalu periksa hasilnya. Jalankan dari ws.
set -euo pipefail
umask 077
source "$(dirname "$0")/../../profile.env"
[[ $# == 2 ]] || die "Pemakaian: build-single-boot.sh LAB_M3 WORK_M4"
lab=$(realpath "$1")
[[ ! -L $2 ]] || die "Symlink work M4 tidak diizinkan"
work=$(realpath -m "$2")
manifest=$(realpath "$PROFILE/../..")
[[ $work != "$WS/"* && $work != "$lab/"* && $work != "$manifest/"* ]] || die "Pisahkan output M4"
[[ ! -e "$lab/common/gki/aarch64/abi.stg" ]] || die "Tinjau ABI resmi pada pin ini"
mode=cold
if [[ -e $work ]]; then
    [[ -f "$work/.m4-cache.json" ]] || die "Gunakan work baru atau cache yang lengkap"
    mode=warm
else
    mkdir "$work"
fi
exec 7<"$work"
flock -n 7 || die "Work M4 sedang digunakan"
exec 8>>"$lab/.full.lock"
flock 8
verify_lab "$lab"
timed_step modules.audit python3 -B "$PROFILE/tools/build/verify-full.py" "$lab"
(cd "$lab" && sha256sum -c evidence/SHA256SUMS)
cache=(python3 -B "$PROFILE/tools/single-boot/m4cache.py")
timed_step M4.cache-check "${cache[@]}" "$mode" "$lab" "$work"
if [[ $mode == cold ]]; then
    timed_step M4.base "$PROFILE/tools/single-boot/relink.sh" "$lab" "$work" base
else
    echo "[M4] cache hit: vmlinux, symvers, single_boot_dlkm.ko"
fi
timed_step M4.finish "$PROFILE/tools/single-boot/finish.sh" "$lab" "$work"
timed_step M4.cache-save "${cache[@]}" save "$lab" "$work"
