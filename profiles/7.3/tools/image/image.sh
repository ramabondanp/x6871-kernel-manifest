#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Susun initramfs, tautkan ke kernel, lalu kemas kedua image di WORK/dist.
set -euo pipefail
umask 077
source "$(dirname "$0")/../common.sh"
[[ $# == 2 ]] || die "Pemakaian: image.sh LAB WORK"
LAB=$(realpath "$1")
[[ ! -L $2 ]] || die "Direktori work tidak boleh berupa symlink"
work=$(realpath -m "$2")
[[ $work != "$WS/"* && $work != "$LAB/"* && $work != "$ROOT/"* ]] || die "Pisahkan work dari sumber"
[[ ! -e "$LAB/common/gki/aarch64/abi.stg" ]] || die "Tinjau ABI resmi pada pin ini"
gki=$LAB/gki
out=$work/out
image_py() { python3 -B "$PROFILE/tools/image/$1.py" "${@:2}"; }

# Kernel di work harus tetap sama dengan kernel yang sudah diperiksa di lab.
check_kernel() {
    cmp "$out/.config" "$gki/.config"
    grep -qx CONFIG_SINGLE_BOOT_LOADER=y "$out/.config"
    cmp "$out/include/config/kernel.release" "$gki/include/config/kernel.release"
    cmp "$out/certs/signing_key.x509" "$gki/signing_key.x509"
    test -s "$out/vmlinux.symvers"
    cmp <(sort "$out/vmlinux.symvers") <(sort "$gki/vmlinux.symvers")
}
copy_kernel() {
    image_py relink copy "$LAB" "$out"
    cp "$gki/Module.symvers" "$gki/vmlinux.symvers" "$out/"
    check_kernel
    mkdir -p "$work/trigger"
    cp "$ROOT/tools/single-boot/"{Makefile,single_boot_dlkm.c} "$work/trigger/"
    kmake "$out" V=1 M="$work/trigger" modules 2>&1 | tee "$work/trigger.log"
}
compress() {
    mv -T "$work/initramfs.cpio.new" "$work/initramfs.cpio"
    zstd "-$ZSTD_LEVEL" -T"$JOBS" -B4M -q "$work/initramfs.cpio" -o "$work/initramfs.cpio.zst.new"
    mv -T "$work/initramfs.cpio.zst.new" "$work/initramfs.cpio.zst"
}
relink() {
    # Invoke the final make directly. GNU make does not pass -o to a
    # recursive make, including the usual make -C source O=out trampoline.
    local make=(kbuild make --no-print-directory -C "$out" -f "$LAB/common/Makefile" O="$out"
                -j"$JOBS" "${TOOL_ARGS[@]}" V=1
                -o include/config/auto.conf -o include/config/auto.conf.cmd -o prepare)
    cmp "$out/.config" "$gki/.config"
    test -s "$out/vmlinux.a"
    # Force a fresh incbin, including when the new file has an old mtime.
    unlink "$out/usr/initramfs_inc_data"
    unlink "$out/usr/initramfs_data.o"
    {
        "${make[@]}" CONFIG_INITRAMFS_SOURCE="$work/initramfs.cpio.zst" usr/initramfs_data.o || exit 1
        cmp "$out/usr/initramfs_inc_data" "$work/initramfs.cpio.zst" || exit 1
        # The thin archive already references usr/initramfs_data.o.
        # Invalidate the aggregate without walking the kernel again.
        touch -c "$out/vmlinux.a" || exit 1
        "${make[@]}" -o . -o vmlinux.a Image Image.lz4 modpost
    } 2>&1 | tee "$work/relink.log"
    image_py relink trace "$work"
    check_kernel
}

cache=cold
if [[ -e $work ]]; then
    [[ -f "$work/.cache.json" ]] || die "Gunakan work baru atau cache yang lengkap"
    cache=warm
else
    mkdir "$work"
fi
exec 7<"$work"
flock -n 7 || die "Direktori work sedang digunakan"
exec 8>>"$LAB/.full.lock"
flock 8
verify_lab "$LAB"
[[ $(cat "$LAB/.kernel-key" 2>/dev/null) == "$(kernel_key)" ]] ||
    die "Kernel belum sesuai pin, jalankan tahap kernel dahulu"
cmp -s "$LAB/revisions" "$LAB/.modules-done" ||
    die "Modul belum dibangun dari sumber ini, jalankan tahap modules dahulu"
timed_step image.modules python3 -B "$PROFILE/tools/verify/modules.py" "$LAB"
(cd "$LAB" && sha256sum -c evidence/SHA256SUMS)
timed_step image.cache image_py cache "$cache" "$LAB" "$work"
if [[ $cache == cold ]]; then
    timed_step image.copy copy_kernel
else
    echo "[image] Pakai ulang kernel dan pemicu loader"
fi
timed_step image.stage image_py stage "$LAB" "$work"
# stage.py hanya menulis arsip baru bila isinya berubah.
if [[ -f $work/initramfs.cpio.new ]]; then
    timed_step image.zstd compress
    timed_step image.relink relink
fi
verify_modules "$LAB"
timed_step image.verify python3 -B "$PROFILE/tools/verify/single_boot.py" "$LAB" "$work"
timed_step image.pack image_py pack "$LAB" "$work" "$MAX_IMAGE_MIB" "$BOOT_SIZE_MIB"
timed_step image.save image_py cache save "$LAB" "$work"
