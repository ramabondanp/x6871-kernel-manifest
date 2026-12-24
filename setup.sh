#!/bin/bash
# Khusus 6.18. Untuk pengembangan utama 7.3 ikuti docs/7.3/build/ci.md.
# Jalankan "$manifest/setup.sh" dari root workspace setelah repo sync.
# Profil stabil 6.18-lts memakai manifest dasar dan overlay LTS.
# Untuk pembanding r13, pakai manifest dasar saja. Lihat docs/6.18/guides/BUILD.md.
set -e

die() { echo "ERROR: $*" >&2; exit 1; }

KVER=${KVER:-6.18}
[ "$KVER" != "6.12" ] || die "KVER=6.12 sudah diarsipkan (checkout commit 03bc2bf bila perlu mereproduksi 6.12)"
[ "$KVER" = "6.18" ] || die "KVER=$KVER tidak didukung oleh setup.sh root (hanya 6.18). Untuk 7.3 gunakan experiment/7.3/setup.sh"
TREE=kernel_device_modules-$KVER
GKI_DIR=common

MGK_MODULE=build/bazel_mgk_rules/bzlmod/mgk.MODULE.bazel
VM=vendor/mediatek/kernel_modules
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
[ -f "$MGK_MODULE" ] || die "$MGK_MODULE tidak ada; jalankan dari root workspace setelah repo sync"
[ -d "$GKI_DIR" ] || die "$GKI_DIR tidak ada (KVER=$KVER)"
[ -d "$TREE" ] || die "$TREE tidak ada"
[ -d "$VM" ] || die "$VM tidak ada"

# Pastikan MGK tidak memakai sumber dari workspace lain.
if [ -e ../vendor/mediatek ] || [ -L ../vendor/mediatek ]; then
  [ ../vendor/mediatek -ef vendor/mediatek ] || \
    die "../vendor/mediatek bukan milik workspace ini; gunakan workspace di bawah direktori induk terpisah"
fi
if [ -e common-$KVER ]; then
  [ common-$KVER -ef "$GKI_DIR" ] || die "common-$KVER tidak menunjuk ke $GKI_DIR workspace ini"
fi

[ -e common-$KVER ] || { ln -sfn "$GKI_DIR" common-$KVER; echo "symlink common-$KVER -> $GKI_DIR"; }

# Bazel 8 menolak glob kosong yang masih dipakai aturan lama.
if [ ! -f device.bazelrc ] || ! grep -q 'incompatible_disallow_empty_glob=false' device.bazelrc; then
  printf 'common --incompatible_disallow_empty_glob=false\n' >> device.bazelrc
  echo 'device.bazelrc: allow empty glob (Bazel 8)'
fi

if [ ! -e ../vendor/mediatek ]; then
  mkdir -p ../vendor
  ln -sfn "$PWD/vendor/mediatek" ../vendor/mediatek
  echo "symlink ../vendor/mediatek -> $PWD/vendor/mediatek"
fi

apply_build_patch() {
  local dir=$1 patch="$HERE/patches/$2.patch" label=$3

  [ -f "$patch" ] || die "$patch tidak ada"
  if git -C "$dir" apply --reverse --check "$patch" 2>/dev/null; then
    echo "$label sudah terpasang"
  elif git -C "$dir" apply --check "$patch"; then
    git -C "$dir" apply "$patch"
    echo "$label terpasang"
  else
    die "patch $2 tidak dapat diterapkan di $dir; cek revisi dan perubahan lokal"
  fi
}

apply_build_patch build/bazel_mgk_rules bazel_mgk_rules-6.18 'bazel_mgk_rules: patch 6.18'

# Salin modul MGK setelah patch. Lepas symlink AOSP agar targetnya tetap utuh.
if [ -L MODULE.bazel ] || ! cmp -s MODULE.bazel "$MGK_MODULE"; then
  rm -f MODULE.bazel
  cp "$MGK_MODULE" MODULE.bazel
  echo "MODULE.bazel <- $MGK_MODULE"
fi

apply_build_patch build/bazel_common_rules bazel_common_rules-6.18 'bazel_common_rules: patch 6.18'
apply_build_patch build/kernel kleaf-localversion-suffix 'Kleaf: patch LOCALVERSION_SUFFIX'

# Gunakan git am agar common tetap bersih. Pertahankan pemeriksaan SHA
# terpisah dari XML agar perubahan pin tidak otomatis mengaktifkan patch.
apply_common_lts_patch() {
  local patch=$1 label=$2 base=$3 head

  [ -f "$patch" ] || die "$patch tidak ada"
  if git -C common apply --reverse --check "$patch" 2>/dev/null; then
    echo "common: patch $label sudah terpasang"
    return
  fi

  head=$(git -C common rev-parse HEAD 2>/dev/null || true)
  if [ "$head" != "$base" ]; then
    echo "common: patch $label dilewati (HEAD $head bukan pin lts $base)" >&2
    return
  fi

  git -C common -c core.hooksPath=/dev/null -c commit.gpgsign=false \
    -c user.name="Rama Bondan Prakoso" -c user.email="ramanarubp@gmail.com" \
    am --committer-date-is-author-date "$patch"
  echo "common: patch $label terpasang (git am)"
}

# Patch ini melewati pemeriksaan SELinux firmware_load saat kernel membaca
# firmware. Hanya pin stabil 6.18-lts yang menerimanya. Lewati pembanding r13.
apply_common_lts_patch \
  "$HERE/patches/common-6.18-selinux-firmware-load-compat.patch" \
  selinux_firmware_load_compat 3a182c7628ca5d85d08438b5772e0033a5a6b35a

echo
echo "Selesai. Ikuti $HERE/docs/6.18/guides/BUILD.md untuk memilih OUT_DIR dan perintah build."
