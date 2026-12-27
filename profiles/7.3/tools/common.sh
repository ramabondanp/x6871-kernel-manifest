# SPDX-License-Identifier: GPL-2.0-only
# Fungsi dan lingkungan untuk semua skrip 7.3. Jalankan skrip dari ws.
die() { echo "ERROR: $*" >&2; exit 1; }

[[ ${KVER:-7.3} == 7.3 && ${DEVICE:-x6871} == x6871 &&
   ${TARGET_DEVICE:-x6871} == x6871 ]] || die "Profil ini khusus X6871 7.3"

# PROFILE berisi pin dan data profil. TOOLS dipakai bersama oleh profil lain.
TOOLS=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
PROFILE=${X6871_PROFILE:-$(dirname "$TOOLS")}
ROOT=$(cd -- "$TOOLS/../../.." && pwd -P)
WS=$(pwd -P)
pin() { sed -n "s/^$1=//p" "$PROFILE/full.lock"; }
source "$ROOT/devices/x6871/device.env"
source "$PROFILE/profile.env"
export TARGET_DEVICE=$DEVICE PLATFORM OVERLAYS KERNEL_NAME ZSTD_LEVEL

[[ -d common && -d $TREE && -d $VENDOR_TREE ]] ||
    die "Jalankan dari direktori ws yang dibuat sync.sh"
cmp -s "$PROFILE/toolchain.lock" toolchain/toolchain.lock ||
    die "Toolchain belum sesuai, jalankan sync.sh lagi"
[[ $ZSTD_LEVEL =~ ^([1-9]|1[0-9])$ ]] || die "ZSTD_LEVEL harus 1..19"
export TMPDIR="$(dirname "$WS")/tmp"
mkdir -p "$TMPDIR"
read -r JOBS BUILD_CPUS BUILD_RAM_MIB < <(python3 "$TOOLS/build/resources.py") ||
    die "Tidak dapat menentukan batas build"
export JOBS
source "$TOOLS/build/env.sh"
source "$TOOLS/build/kbuild.sh"

# Lingkungan yang berubah memerlukan lab baru. Selain itu Kbuild cukup inkremental.
# Naikkan format bila susunan lab berubah, agar lab lama dibuat ulang.
config_key() {
    { echo "format=2"
      cat "$PROFILE/toolchain.lock" "$TOOLS/build/env.sh"
      echo "ccache=${USE_CCACHE:-0}"; } | sha256sum | cut -d' ' -f1
}
kernel_key() {
    { config_key; pin common_commit; echo "$KERNEL_NAME"
      cat "$TOOLS"/build/{kbuild,kernel}.sh
      grep -v '^#' "$PROFILE/patches/single-boot/series" |
          (cd "$PROFILE/patches/single-boot" && xargs cat); } | sha256sum | cut -d' ' -f1
}
# Isi daftar modul X6871 setelah @include dibaca.
module_lists() {
    local name lists=()
    for name in modules.load modules.load.recovery {recovery,stage2,ondemand}-modules.txt; do
        [[ -f $PROFILE/devices/x6871/$name ]] && lists+=("$PROFILE/devices/x6871/$name") ||
            lists+=("$ROOT/devices/x6871/$name")
    done
    python3 -B "$ROOT/tools/module_list.py" "${lists[@]}" \
        "$PROFILE"/devices/x6871/dlkm/{vendor,odm}_dlkm/full/modules.{txt,load}
}
# Modul juga bergantung pada konfigurasi perangkat, daftar modul dan aturan pembangunnya.
modules_key() {
    { kernel_key; module_lists; pin commit; pin vendor_commit; echo "$DEVICE $PLATFORM $OVERLAYS"
      cat "$TOOLS"/build/{modules.sh,module_rules.py,objects.py}; } | sha256sum | cut -d' ' -f1
}

# Ambil satu commit tanpa memotong riwayat clone yang lengkap.
fetch_commit() {
    local repo=$1 url=$2 commit=$3 depth=()
    git -C "$repo" cat-file -e "$commit^{commit}" 2>/dev/null && return
    [[ -n $(git -C "$repo" rev-list -n1 --all 2>/dev/null) &&
       $(git -C "$repo" rev-parse --is-shallow-repository) == false ]] || depth=(--depth=1)
    git -C "$repo" fetch -q --no-tags "${depth[@]}" "$url" "$commit" || die "Commit $commit tidak tersedia di $url"
}

verify_source() {
    local repo=$1 prefix=$2
    [[ $(git -C "$repo" rev-parse HEAD) == "$(pin "${prefix}commit")" &&
       $(git -C "$repo" rev-parse 'HEAD^{tree}') == "$(pin "${prefix}tree")" ]] ||
        die "Commit atau tree $repo berbeda dari full.lock"
}
verify_modules() {
    local path
    for path in "$TREE" "$VENDOR_TREE"; do
        [[ -z $(git -C "$1/$path" status --porcelain) ]] || die "Sumber berubah di $1/$path"
    done
    verify_source "$1/$TREE" ""
    verify_source "$1/$VENDOR_TREE" vendor_
}
verify_lab() {
    [[ $1 != "$WS" && $1 != "$WS/"* && -d $1/common/.git && ! -L $1/common ]] ||
        die "Salinan sumber tidak valid: $1"
    cmp -s "$PROFILE/full.lock" "$1/full.lock" ||
        die "Lab belum sesuai full.lock, jalankan tahap source dahulu"
    verify_source "$1/common" common_
    python3 -B "$TOOLS/build/patches.py" check "$1" || die "Sumber common berubah"
    verify_modules "$1"
}

# Hasil tahap sebelumnya harus berasal dari sumber dan konfigurasi yang sekarang.
require_kernel() {
    [[ $(cat "$1/.kernel-key" 2>/dev/null) == "$(kernel_key)" ]] ||
        die "Kernel belum sesuai pin atau konfigurasi, jalankan tahap kernel dahulu"
}
require_modules() {
    require_kernel "$1"
    [[ $(cat "$1/.modules-key" 2>/dev/null) == "$(modules_key)" ]] ||
        die "Modul belum sesuai sumber atau konfigurasi, jalankan tahap modules dahulu"
}
require_image() {
    require_modules "$1"
    cmp -s "$1/.modules-key" "$2/.modules-key" ||
        die "Paket belum dibuat dari modul ini, jalankan tahap image dahulu"
    [[ -f $2/out/vmlinux && -d $2/stage/rd/lib/modules ]] &&
        python3 -B "$TOOLS/image/pack.py" --check "$2/dist" ||
        die "Isi $2 tidak lengkap atau berubah. Periksa paket, lalu jalankan tahap image dahulu"
}

# Catat waktu tahap yang selesai. Jangan bungkus dengan if agar set -e tetap berlaku.
timed_step() {
    local name=$1 start=$SECONDS
    shift
    "$@"
    printf '[time] %s %ds\n' "$name" "$((SECONDS - start))" >&2
}
