#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bangun kernel dan modul GKI, lalu ekspor hasilnya ke LAB/gki.
set -euo pipefail
source "$(dirname "$0")/../common.sh"
[[ $# == 1 ]] || die "Pemakaian: kernel.sh LAB"
LAB=$(realpath "$1")
exec 8>>"$LAB/.full.lock"
flock 8
verify_lab "$LAB"
key=$(kernel_key)
if [[ $(cat "$LAB/.kernel-key" 2>/dev/null) == "$key" ]]; then
    echo "Kernel sudah sesuai pin dan toolchain"
    exit 0
fi
rm -f "$LAB/.kernel-key" "$LAB/.modules-key"
rm -rf "$LAB/evidence" "$LAB/gki"
out=$LAB/kernel
gki=$LAB/gki
mkdir -p "$out"

echo "$KERNEL_NAME" | update "$out/localversion"
# Semua simbol diekspor karena modul GKI dikemas bersama kernel yang sama.
{
    cat "$LAB/common/arch/arm64/configs/gki_defconfig"
    echo 'CONFIG_SINGLE_BOOT_LOADER=y'
    echo 'CONFIG_MODULE_SIG_PROTECT_LIST=""'
} | configure "$out"
kmake "$out" Image Image.lz4 modules
awk -F '\t' '$3 == "vmlinux"' "$out/Module.symvers" | update "$out/vmlinux.symvers"

# Ekspor modul bertanda tangan tanpa simbol debug, per jalur dan nama datar.
stage=$LAB/gki.stage
rm -rf "$stage"
kmake "$out" -s INSTALL_MOD_PATH="$stage" INSTALL_MOD_STRIP=1 modules_install
release=$(cat "$out/include/config/kernel.release")
mv "$stage/lib/modules/$release/kernel" "$gki"
rm -rf "$stage"
mkdir -p "$gki/include/config"
find "$gki" -mindepth 2 -name '*.ko' -exec ln -t "$gki" {} +
cp "$out"/{.config,Module.symvers,vmlinux.symvers,certs/signing_key.x509} "$gki/"
cp "$out/include/config/kernel.release" "$gki/include/config/"
cp "$PROFILE/toolchain.lock" "$TOOLS/build/env.sh" "$gki/"
ln "$out/vmlinux" "$out"/arch/arm64/boot/{Image,Image.lz4} "$gki/"
# android-mainline tidak memiliki daftar KMI, jadi daftarnya kosong.
{
    [[ ! -d $LAB/common/gki/aarch64/symbols ]] || cat "$LAB"/common/gki/aarch64/symbols/*
} | sed '/^[[:space:]]*\(#\|\[\|$\)/d' | awk '{print $1}' | sort -u > "$gki/abi_symbollist.raw"
python3 -B "$TOOLS/verify/gki.py" "$LAB"
python3 -B "$TOOLS/image/relink.py" snapshot "$LAB"
echo "$key" > "$LAB/.kernel-key"
