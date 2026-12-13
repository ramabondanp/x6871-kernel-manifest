#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Buat salinan lokal yang bergantung pada penyimpanan objek Repo.
set -euo pipefail
source "$(dirname -- "$0")/profile.env"
[[ $# == 1 ]] || die "Pemakaian: prepare-full.sh DIREKTORI_BARU"
python3 "$PROFILE/verify-manifest.py" --ws "$WS" --full
dest=$(realpath -m -- "$1")
[[ $dest != "$WS/"* && $dest != "$WS" ]] || die "Gunakan direktori di luar workspace Repo"
mkdir -m 700 -- "$dest"
mkdir "$dest"/{out,cache,staging}
for tree in common "$TREE"; do
    [[ -z $(git -C "$tree" status --porcelain) ]] || die "$tree tidak bersih"
done
commit=$(sed -n 's/^commit=//p' "$PROFILE/full.lock")
source_repo="$WS/$TREE"
if ! git -C "$source_repo" cat-file -e "$commit^{commit}" 2>/dev/null; then
    source_repo=$(git -C "$TREE" remote get-url alps)
fi
git init -q "$dest/$TREE"
git -C "$dest/$TREE" fetch -q --no-tags --depth=1 "$source_repo" "$commit"
git -C "$dest/$TREE" checkout -q --detach "$commit"
verify_full_modules "$dest/$TREE"
cp "$PROFILE/full.lock" "$dest/"
git clone --quiet --shared --no-checkout common "$dest/common"
git -C "$dest/common" checkout --quiet --detach "$(git -C common rev-parse HEAD)"
ln -s "$WS/vendor" "$WS/prebuilts" "$dest/"
series="$PROFILE/patches/common-7.3"
cd "$dest"
for tree in common "$TREE"; do
    git -C "$tree" rev-parse HEAD
done > revisions
cd common
patches=()
while IFS= read -r name || [[ -n $name ]]; do
    [[ -z $name || $name == \#* ]] && continue
    [[ $name == *.patch && $name != /* && $name != *..* ]] || die "Nama patch tidak valid"
    patches+=("$series/$name")
done < "$series/series"
(( ${#patches[@]} )) || die "Seri patch kosong"
(cd "$series" && sha256sum series "${patches[@]#"$series/"}") > ../SHA256SUMS
for p in "${patches[@]}"; do git apply --index "$p"; done
git diff --cached --check
for ((i=${#patches[@]}-1; i>=0; i--)); do git apply --index -R "${patches[i]}"; done
[[ -z $(git status --porcelain) ]] || die "Pelepasan patch tidak bersih"
for p in "${patches[@]}"; do git apply --index "$p"; done
echo "Seri GKI dan commit modul teruji di $dest"
