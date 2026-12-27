#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Siapkan atau selaraskan salinan sumber ke full.lock. Checkout di ws tidak disentuh.
set -euo pipefail
source "$(dirname -- "$0")/../../profile.env"
[[ $# == 1 ]] || die "Pemakaian: source.sh LAB"
LAB=$(realpath -m -- "$1")
[[ $LAB != "$WS" && $LAB != "$WS/"* && ! -L $1 ]] || die "Gunakan direktori di luar workspace"
python3 -B "$PROFILE/tools/build/pins.py"
mkdir -p "$LAB"
exec 8>>"$LAB/.full.lock"
flock 8
single=(python3 -B "$PROFILE/tools/single-boot/reuse.py")

# Ambil hanya commit yang dikunci. Clone di ws boleh berada di cabang lain.
fetch_pin() {
    local path=$1 commit=$2
    [[ -d $LAB/$path/.git ]] || git init -q "$LAB/$path"
    git -C "$LAB/$path" cat-file -e "$commit^{commit}" 2>/dev/null && return
    fetch_commit "$WS/$path" "$(git -C "$WS/$path" remote get-url alps)" "$commit"
    git -C "$LAB/$path" fetch -q --no-tags --depth=1 "$WS/$path" "$commit"
}
for row in "common common_" "$TREE " "$VENDOR_TREE vendor_"; do
    path=${row%% *} commit=$(pin "${row#* }commit")
    fetch_pin "$path" "$commit"
    if [[ $path == common ]]; then
        # Pasang ulang patch hanya bila pin atau seri berubah agar waktu berkas tetap.
        if [[ -f $LAB/.pilot-tree && $(git -C "$LAB/common" rev-parse HEAD) == "$commit" ]] &&
           "${single[@]}" source "$LAB" 2>/dev/null; then
            continue
        fi
        [[ ! -f $LAB/.pilot-tree ]] || "${single[@]}" detach "$LAB"
    fi
    if git -C "$LAB/$path" rev-parse -q --verify HEAD >/dev/null; then
        [[ -z $(git -C "$LAB/$path" status --porcelain) ]] || die "Sumber berubah di $LAB/$path"
    fi
    git -C "$LAB/$path" checkout -q --detach "$commit"
    [[ $path != common ]] || "${single[@]}" prepare "$LAB"
done
cp "$PROFILE"/{full,toolchain}.lock "$LAB/"
for path in common "$TREE" "$VENDOR_TREE"; do
    git -C "$LAB/$path" rev-parse HEAD
done > "$LAB/revisions"
verify_lab "$LAB"
[[ -f $LAB/.config-key ]] || config_key > "$LAB/.config-key"
echo "Sumber sesuai full.lock di $LAB"
