# SPDX-License-Identifier: GPL-2.0-only
# Lingkungan Kbuild untuk semua tahap. Perubahan di sini membangun ulang kernel.
WS=${WS:-$(pwd -P)}
export PATH="$WS/toolchain/bin:$PATH" LIBCLANG_PATH="$WS/toolchain/lib"
export ARCH=arm64 LC_ALL=C TZ=UTC PYTHONDONTWRITEBYTECODE=1
export KCFLAGS=-D__ANDROID_COMMON_KERNEL__ KBUILD_GENDWARFKSYMS_STABLE=1
# Android memakai versi rustc tetap agar CRC simbol Rust tidak ikut nama build.
export RUSTC_FORCE_RUSTC_VERSION=rustc-android
export KBUILD_BUILD_USER=rama982 KBUILD_BUILD_HOST=build-host KBUILD_BUILD_VERSION=1
unset MAKEFLAGS MFLAGS PROCMACROLDFLAGS KCONFIG_EXT_PREFIX KBUILD_MIXED_TREE
[[ $(TZ=Asia/Jakarta date +%Z) == WIB ]] || { echo "ERROR: Zona Asia/Jakarta tidak ada. Pasang tzdata" >&2; exit 1; }
TOOL_ARGS=(LLVM=1 DEPMOD=depmod)
if [[ ${USE_CCACHE:-0} == 1 ]]; then
    export CCACHE_DIR="${CCACHE_DIR:-$(dirname "$WS")/ccache}"
    TOOL_ARGS+=("CC=ccache clang")
fi

# Jalankan perintah dengan flag dan waktu build yang tetap untuk salinan LAB.
# Waktu berasal dari commit common dan ditulis dalam WIB. date dan tar hanya
# mengenal nama WIB selama TZ memakai zona yang sama.
kbuild() {
    local stamp TZ=Asia/Jakarta
    stamp=$(git -C "$LAB/common" log -1 --format=%cd --date='format-local:%a %b %d %H:%M:%S %Z %Y' HEAD)
    KBUILD_BUILD_TIMESTAMP="$stamp" KCFLAGS="$KCFLAGS -ffile-prefix-map=$LAB/=" "$@"
}

# Pakai: kmake OUT [argumen make]. Versi berasal dari berkas localversion,
# jadi sembunyikan Git dari setlocalversion.
kmake() {
    local out=$1
    shift
    kbuild env GIT_DIR=/nonexistent make -C "$LAB/common" O="$out" -j"$JOBS" "${TOOL_ARGS[@]}" "$@"
}

# Gabungkan fragmen dari stdin. Pertahankan waktu .config bila masukannya sama.
configure() {
    local out=$1
    shift
    cat > "$out/.config.new"
    if ! cmp -s "$out/.config.new" "$out/.config.in" || [[ ! -f $out/.config ]]; then
        cp "$out/.config.new" "$out/.config"
        cp "$out/.config.new" "$out/.config.in"
    fi
    rm "$out/.config.new"
    kmake "$out" -s olddefconfig "$@"
}

# Tulis stdin ke berkas hanya bila isinya berubah.
update() {
    cat > "$1.new"
    if cmp -s "$1.new" "$1"; then rm "$1.new"; else mv "$1.new" "$1"; fi
}
