#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bangun kernel dan modul GKI, lalu ekspor hasilnya ke LAB/gki.
set -euo pipefail
source "$(dirname -- "$0")/../../profile.env"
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
rm -f "$LAB/.kernel-key"
rm -rf "$LAB/evidence" "$LAB/gki"
out=$LAB/kernel
gki=$LAB/gki
mkdir -p "$out"

constant() { sed -n "s/^$1=\"\{0,1\}\([^\"]*\)\"\{0,1\}$/\1/p" "$LAB/common/bazel/constants.scl"; }
branch=$(constant BRANCH)
commit=$(pin common_commit)
echo "-${branch%-*}-$(constant KMI_GENERATION)-g${commit:0:12}-$DEVICE$LOCALVERSION_SUFFIX" |
    update "$out/localversion"
# Semua simbol diekspor karena modul GKI dikemas bersama kernel yang sama.
{
    cat "$LAB/common/arch/arm64/configs/gki_defconfig" "$LAB/single_boot/loader.config"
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
cp "$PROFILE/toolchain.lock" "$PROFILE/tools/build/env.sh" "$gki/"
ln "$out/vmlinux" "$out"/arch/arm64/boot/{Image,Image.lz4} "$gki/"
sed '/^[[:space:]]*\(#\|\[\|$\)/d' "$LAB"/common/gki/aarch64/symbols/* |
    awk '{print $1}' | sort -u > "$gki/abi_symbollist.raw"
python3 -B "$PROFILE/tools/build/verify-gki.py" "$LAB"
python3 -B "$PROFILE/tools/single-boot/reuse.py" snapshot "$LAB"
echo "$key" > "$LAB/.kernel-key"
