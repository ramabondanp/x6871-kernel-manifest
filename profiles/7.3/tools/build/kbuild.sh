# SPDX-License-Identifier: GPL-2.0-only
# Fungsi Kbuild untuk semua tahap. Kbuild melacak flag, konfigurasi, nama rilis
# dan timestamp, jadi perubahan di sini cukup dibangun secara inkremental.
[[ $(TZ=Asia/Jakarta date +%Z) == WIB ]] || die "Zona Asia/Jakarta tidak ada. Pasang tzdata"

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
