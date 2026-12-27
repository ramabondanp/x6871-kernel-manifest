#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Siapkan tiga repo sumber terkunci dan toolchain. Aman dijalankan ulang.
set -euo pipefail
umask 077
profile=$(cd "$(dirname "$0")" && pwd -P)
[[ $# == 1 && $1 != -* ]] || { echo "Pemakaian: sync.sh DIREKTORI" >&2; exit 2; }
for tool in git python3 curl xz make cmake cc bc bison flex openssl lz4 zstd cpio depmod; do
    command -v "$tool" >/dev/null || { echo "$tool belum terpasang" >&2; exit 1; }
done
mkdir -p "$1/ws" "$1/tmp"
cd "$1/ws"
export TMPDIR="$(dirname "$PWD")/tmp"

# Checkout yang kotor atau berada di cabang dibiarkan. Builder mengambil pin dari
# objek Git di sini, bukan dari berkas checkout.
checkout() {
    local path=$1 url=https://github.com/ramabondanp/$2.git commit=$3 depth=(--depth=1)
    if [[ ! -e $path/.git ]]; then
        mkdir -p "$path"
        git init -q "$path"
        git -C "$path" remote add alps "$url"
    fi
    if ! git -C "$path" cat-file -e "$commit^{commit}" 2>/dev/null; then
        echo "Mengambil $path ${commit:0:12}"
        # Batasi riwayat hanya pada clone baru atau yang memang dangkal.
        if git -C "$path" rev-parse -q --verify HEAD >/dev/null &&
           [[ $(git -C "$path" rev-parse --is-shallow-repository) == false ]]; then
            depth=()
        fi
        git -C "$path" fetch -q --no-tags "${depth[@]}" "$url" "$commit"
    fi
    if git -C "$path" rev-parse -q --verify HEAD >/dev/null &&
       { git -C "$path" symbolic-ref -q HEAD >/dev/null || [[ -n $(git -C "$path" status --porcelain) ]]; }; then
        echo "$path memakai cabang atau perubahan lokal, checkout dibiarkan"
        return
    fi
    git -C "$path" checkout -q --detach "$commit"
}
mapfile -t pins < <(python3 -B "$profile/tools/build/pins.py" common_commit commit vendor_commit)
(( ${#pins[@]} == 3 )) || exit 1
checkout common android_kernel_common-7.3 "${pins[0]}"
checkout kernel_device_modules-7.3 alps-kernel_device_modules "${pins[1]}"
checkout vendor/mediatek/kernel_modules alps-vendor_mediatek_kernel_modules "${pins[2]}"
"$profile/tools/build/toolchain.sh" "$PWD/toolchain"
echo "Workspace siap. Jalankan dari $PWD:"
echo "  ${X6871_PROFILE:-$profile}/build.sh"
