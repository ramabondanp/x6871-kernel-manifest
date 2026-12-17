#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Siapkan profil 7.3 tanpa menyunting proyek milik Repo.
set -euo pipefail
source "$(dirname -- "$0")/profile.env"

for tool in repo git rsync python3; do
    command -v "$tool" >/dev/null || die "$tool tidak ada di PATH"
done
mkdir -p "$TMPDIR"
python3 "$PROFILE/tools/build/verify-manifest.py" --ws "$WS"
[[ -z $(git -C common status --porcelain) ]] || die "Checkout common harus bersih"
[[ MODULE.bazel -ef build/kernel/kleaf/bzlmod/bazel.MODULE.bazel ]] ||
    die "MODULE.bazel harus berasal dari Kleaf 7.3"
[[ ! -e prebuilts/rust-toolchain/linux-x86 ]] || die "Rust linux-x86 membayangi linux-musl-x86"
grep -q '"x6871": x6871_runtime_modules' "$TREE/kernel/kleaf/devices/registry.bzl" ||
    die "X6871 belum terdaftar"
for fragment in $OVERLAYS; do
    [[ -f $TREE/kernel/configs/$fragment ]] || die "Overlay tidak ditemukan: $fragment"
done

# Baca konstanta sebagai data, tanpa mengeksekusi Starlark sebagai shell.
constant() { sed -n "s/^${1}=\"\([^\"]*\)\"$/\1/p" common/bazel/constants.scl; }
clang=$(constant CLANG_VERSION)
rust=$(constant RUSTC_VERSION)
[[ $(constant BRANCH) == android18-7.3 && -n $clang && -n $rust ]] || die "Konstanta GKI tidak cocok"
[[ -x prebuilts/clang/host/linux-x86/clang-$clang/bin/clang ]] || die "Clang $clang tidak tersedia"
[[ -x prebuilts/rust-toolchain/linux-musl-x86/$rust/bin/rustc ]] || die "Rust $rust tidak tersedia"

mkdir -p "$OUT/m1" "$OUT/mgk"
repo manifest -r -o "$OUT/m1/manifest.xml"
# Simpan salinan kecil aturan MGK dan MODULE.bazel di luar checkout GKI.
# Buat ulang di direktori sementara agar kegagalan patch tidak merusak setup lama.
stage=$(mktemp -d "$OUT/mgk/setup.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/build"
for path in build/kernel common external prebuilts tools vendor "$TREE"; do
    ln -s "$WS/$path" "$stage/$path"
done
for rules in bazel_common_rules bazel_mgk_rules; do
    dest="$stage/build/$rules"
    mkdir "$dest"
    git -C "build/$rules" archive HEAD | tar -x -C "$dest"
    git -C "$dest" apply "$PROFILE/patches/$rules-7.3.patch"
done
cp -L MODULE.bazel "$stage/MODULE.bazel"
printf '\ninclude("//build/bazel_mgk_rules/bzlmod:mgk_repo.MODULE.bazel")\n' >> "$stage/MODULE.bazel"

if [[ -e $MGK_WS || -L $MGK_WS ]]; then
    [[ -d $MGK_WS && ! -L $MGK_WS ]] || die "Workspace MGK tidak valid"
    diff -qr --no-dereference --exclude='bazel-*' "$stage" "$MGK_WS" ||
        die "Salinan MGK berbeda. Pindahkan $MGK_WS lalu ulangi setup."
else
    mv -T "$stage" "$MGK_WS"
fi
echo "Profil $KVER siap untuk $TARGET_DEVICE, Clang $clang, Rust $rust"
