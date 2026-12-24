#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Buat salinan lokal yang bergantung pada penyimpanan objek Repo.
set -euo pipefail
source "$(dirname -- "$0")/../../profile.env"
[[ $# == 1 ]] || die "Pemakaian: prepare-full.sh DIREKTORI_BARU"
python3 "$PROFILE/tools/build/verify-manifest.py" --ws "$WS" --full
dest=$(realpath -m -- "$1")
[[ $dest != "$WS/"* && $dest != "$WS" ]] || die "Gunakan direktori di luar workspace Repo"
mkdir -m 700 -- "$dest"
mkdir "$dest"/{out,cache,staging}
for tree in common "$TREE" "$VENDOR_TREE"; do
    [[ -z $(git -C "$tree" status --porcelain) ]] || die "$tree tidak bersih"
done
checkout_module() {
    local path=$1 prefix=$2 commit source_repo="$WS/$1"
    commit=$(sed -n "s/^${prefix}commit=//p" "$PROFILE/full.lock")
    if ! git -C "$source_repo" cat-file -e "$commit^{commit}" 2>/dev/null; then
        source_repo=$(git -C "$path" remote get-url alps)
    fi
    git init -q "$dest/$path"
    git -C "$dest/$path" fetch -q --no-tags --depth=1 "$source_repo" "$commit"
    git -C "$dest/$path" checkout -q --detach "$commit"
}
checkout_module "$TREE" ""
checkout_module "$VENDOR_TREE" vendor_
verify_full_modules "$dest/$TREE"
cp "$PROFILE/full.lock" "$dest/"
git clone --quiet --shared --no-checkout common "$dest/common"
git -C "$dest/common" checkout --quiet --detach "$(git -C common rev-parse HEAD)"
ln -s "$WS/prebuilts" "$dest/"
cd "$dest"
for tree in common "$TREE" "$VENDOR_TREE"; do
    git -C "$tree" rev-parse HEAD
done > revisions
(cd "$PROFILE" && sha256sum local_manifest-7.3.xml) > SHA256SUMS
if [[ ${REUSE_GKI:-0} == 1 ]]; then
    python3 -B "$PROFILE/tools/single-boot/reuse.py" prepare "$dest"
fi
verify_full_common "$dest"
echo "Fork common dan commit modul teruji di $dest"
