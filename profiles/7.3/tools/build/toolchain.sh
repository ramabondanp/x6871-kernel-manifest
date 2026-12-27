#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Pasang toolchain terkunci ke direktori baru. Jalankan lewat sync.sh.
set -euo pipefail
[[ $# == 1 ]] || { echo "Pemakaian: toolchain.sh DIREKTORI" >&2; exit 2; }
lock=${X6871_PROFILE:-$(cd "$(dirname "$0")/../.." && pwd -P)}/toolchain.lock
dest=$(realpath -m "$1")
if cmp -s "$lock" "$dest/toolchain.lock"; then
    echo "Toolchain sudah sesuai dengan toolchain.lock"
    exit 0
fi
[[ ! -e $dest || -f $dest/toolchain.lock ]] || { echo "$dest bukan toolchain milik profil ini" >&2; exit 1; }
for tool in curl xz cc make cmake; do
    command -v "$tool" >/dev/null || { echo "$tool belum terpasang" >&2; exit 1; }
done
echo '#include <elfutils/libdw.h>' | cc -E - >/dev/null 2>&1 || { echo "libdw-dev belum terpasang" >&2; exit 1; }

# Unduhan yang sudah lolos hash dipakai lagi bila pemasangan terputus.
cache=$(dirname "$dest")/toolchain.downloads
mkdir -p "$cache"
tmp=$(mktemp -d "$dest.new.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
while read -r name hash url; do
    [[ -n $name && $name != "#" ]] || continue
    file=$cache/$name
    if ! echo "$hash  $file" | sha256sum --status -c - 2>/dev/null; then
        echo "Mengunduh $name"
        mkdir -p "$(dirname "$file")"
        curl -fL --retry 5 --retry-all-errors --connect-timeout 30 -sS -o "$file.part" "$url"
        if [[ $url == *format=TEXT ]]; then
            base64 -d "$file.part" > "$file.raw"
            mv "$file.raw" "$file.part"
        fi
        echo "$hash  $file.part" | sha256sum --quiet -c -
        mv "$file.part" "$file"
    fi
done < "$lock"

out=$tmp/toolchain
mkdir -p "$out/android" "$tmp"/{bindgen,dwarves}
tar -C "$out" --strip-components=1 -xf "$cache"/llvm-*.tar.xz
export PATH="$out/bin:$PATH" LC_ALL=C
export LIBCLANG_PATH=$out/lib
jobs=$(nproc)
tar -C "$tmp/bindgen" --strip-components=1 -xf "$cache"/bindgen-cli-*.crate
CARGO_HOME=$tmp/cargo cargo install --quiet --locked --jobs "$jobs" --no-track \
    --path "$tmp/bindgen" --root "$out"
tar -C "$tmp/dwarves" --strip-components=1 -xf "$cache"/dwarves-*.tar.xz
cmake -S "$tmp/dwarves" -B "$tmp/dwarves/build" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_SHARED_LIBS=OFF > "$tmp/cmake.log" || { cat "$tmp/cmake.log" >&2; exit 1; }
make -C "$tmp/dwarves/build" -j"$jobs" pahole > "$tmp/make.log" 2>&1 || { tail -40 "$tmp/make.log" >&2; exit 1; }
install -m 755 "$tmp/dwarves/build/pahole" "$out/bin/pahole"
for script in mkbootimg unpack_bootimg avbtool; do
    install -m 755 "$cache/$script.py" "$out/android/$script.py"
    ln -s "../android/$script.py" "$out/bin/$script"
done
install -D -m 644 "$cache/gki/generate_gki_certificate.py" "$out/android/gki/generate_gki_certificate.py"
touch "$out/android/gki/__init__.py"

# Pastikan tiap alat dapat dijalankan sebelum mengganti versi lama.
clang --version | head -1
rustc --version
bindgen --version
echo "pahole $(pahole --version)"
mkbootimg --help >/dev/null
unpack_bootimg --help >/dev/null
avbtool version
cp "$lock" "$out/"
rm -rf -- "$dest"
mv "$out" "$dest"
rm -rf -- "$cache"
