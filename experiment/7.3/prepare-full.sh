#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Buat salinan lokal yang bergantung pada penyimpanan objek Repo.
set -euo pipefail
source "$(dirname -- "$0")/profile.env"
[[ $# == 1 ]] || die "Pemakaian: prepare-full.sh DIREKTORI_BARU"
python3 "$PROFILE/verify-manifest.py" --ws "$WS"
dest=$(realpath -m -- "$1")
[[ $dest != "$WS/"* && $dest != "$WS" ]] || die "Gunakan direktori di luar workspace Repo"
mkdir -m 700 -- "$dest"
mkdir "$dest"/{out,cache,staging}
for tree in common "$TREE"; do
    [[ -z $(git -C "$tree" status --porcelain) ]] || die "$tree tidak bersih"
    git clone --quiet --shared --no-checkout "$tree" "$dest/$tree"
    git -C "$dest/$tree" checkout --quiet --detach "$(git -C "$tree" rev-parse HEAD)"
done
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
cd "$dest/$TREE"
module_dir="$PROFILE/patches/modules-7.3"
git apply --index "$module_dir/scheduler.patch" "$module_dir/pelt.patch"
git diff --cached --check
git apply --index -R "$module_dir/pelt.patch" "$module_dir/scheduler.patch"
[[ -z $(git status --porcelain) ]] || die "Pelepasan patch modul tidak bersih"
git apply --index "$module_dir/scheduler.patch" "$module_dir/pelt.patch"
expected=$(sed -n 's/^tree=//p' "$module_dir/full.lock")
[[ $(git write-tree) == "$expected" ]] || die "Isi modul berbeda dari full.lock"
cp "$module_dir/full.lock" "$dest/"
(cd "$module_dir" && sha256sum scheduler.patch pelt.patch full.lock) > ../MODULES.SHA256
echo "Seri GKI dan modul teruji di $dest"
