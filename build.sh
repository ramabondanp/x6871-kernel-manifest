#!/bin/bash
# Khusus 6.18. Untuk pengembangan utama 7.3 ikuti docs/7.3/build/ci.md.
# Build kernel_device_modules-<KVER> (default DEVICE=x6871, KVER=6.18).
# Jalankan dari root workspace kernel.
#
#   ./build.sh                              # user, device=x6871, KVER=6.18
#   DEVICE=x6871 ./build.sh user            # eksplisit memilih profil perangkat
#   ./build.sh gki                          # build lokal boot-lz4.img + system_dlkm 6.18
#   ./build.sh userdebug                    # userdebug, device=x6871
#
# Profil perangkat dibaca dari devices/<DEVICE>/device.env (PLATFORM,
# OVERLAYS, dll.) dan dapat di-override lewat variabel lingkungan.
# Allowlist modul OOT berasal dari kernel/kleaf/devices/registry.bzl sesuai
# TARGET_DEVICE. Lihat docs/6.18/guides/BUILD.md.
#
# Tiga hal yang wajib, semuanya dari build.sh MTK/Samsung asli:
#   --allow_ddk_unsafe_headers=1
#   --user_ddk_unsafe_headers=//kernel_device_modules-<KVER>:mtk_use_gki_unsafe_headers
#     ^ ini yang membuat header privat kernel terlihat di sandbox DDK.
#       --allow_ddk_unsafe_headers saja TIDAK cukup (daftar AOSP tidak
#       memuat header MTK) -> "fatal error: file not found".
#   --repo_env=SUPPORT_PLATFORM=<soc>
#     ^ tanpa ini semua 14 platform ikut dibangun.
set -e

die() { echo "ERROR: $*" >&2; exit 1; }

HERE=$(cd -- "$(dirname -- "$0")" && pwd)
KVER=${KVER:-6.18}
[ "$KVER" != "6.12" ] || die "KVER=6.12 sudah diarsipkan (checkout commit 03bc2bf bila perlu mereproduksi 6.12)"
[ "$KVER" = "6.18" ] || die "KVER=$KVER tidak didukung oleh build.sh root (hanya 6.18). Untuk 7.3 gunakan experiment/7.3/build-kernelsu.sh"
KCODE=64_k618
TREE=kernel_device_modules-$KVER
[ -x tools/bazel ] || die "jalankan dari root workspace kernel (tools/bazel tidak ada)"
[ -d "$TREE" ] || die "$TREE tidak ada"
VARIANT=${1:-user}
DEVICE=${DEVICE:-x6871}

USER_PLATFORM_SET=${PLATFORM+1}
USER_PLATFORM=${PLATFORM:-}
USER_OVERLAYS_SET=${OVERLAYS+1}
USER_OVERLAYS=${OVERLAYS:-}

DEV_ENV="$HERE/devices/$DEVICE/device.env"
[ -f "$DEV_ENV" ] || { echo "ERROR: profil perangkat tidak ditemukan: $DEV_ENV" >&2; exit 1; }
# shellcheck disable=SC1090
source "$DEV_ENV"

[ -n "$USER_PLATFORM_SET" ] && PLATFORM="$USER_PLATFORM"
[ -n "$USER_OVERLAYS_SET" ] && OVERLAYS="$USER_OVERLAYS"

# Jangan pakai /tmp. Override dengan TMPDIR=... kalau perlu.
export TMPDIR=${TMPDIR:-$PWD/../tmp}
mkdir -p "$TMPDIR"

TARGET="//$TREE:mgk_${KCODE}_customer_modules_install.${VARIANT}"
OUT=${OUT_DIR:-$PWD/out_bazel}

export BAZEL_DO_NOT_DETECT_CPP_TOOLCHAIN=1

if [ "$VARIANT" = "gki" ]; then
  echo "kernel  : $KVER (common GKI images)"
  echo "targets : //common:kernel_aarch64_gki_artifacts //common:kernel_aarch64_system_dlkm_image"
  [ -n "${LOCALVERSION_SUFFIX:-}" ] && echo "suffix  : $LOCALVERSION_SUFFIX"
  exec tools/bazel --output_user_root="$OUT" build \
    --config=stamp \
    --repo_manifest="$PWD/$TREE/fake_manifest.xml" \
    //common:kernel_aarch64_gki_artifacts \
    //common:kernel_aarch64_system_dlkm_image
fi

echo "kernel  : $KVER ($TREE)"
echo "device  : $DEVICE"
echo "target  : $TARGET"
echo "platform: $PLATFORM"
echo "variant : $VARIANT"
echo "overlays: ${OVERLAYS:-(tidak ada)}"

exec tools/bazel --output_user_root="$OUT" build \
  --config=stamp \
  --repo_manifest="$PWD/$TREE/fake_manifest.xml" \
  --experimental_writable_outputs \
  --allow_ddk_unsafe_headers=1 \
  --user_ddk_unsafe_headers=//$TREE:mtk_use_gki_unsafe_headers \
  --repo_env=KERNEL_VERSION=kernel-$KVER \
  --repo_env=KERNEL_BUILD_VARIANT="$VARIANT" \
  --repo_env=DEFCONFIG_OVERLAYS="$OVERLAYS" \
  --repo_env=SUPPORT_PLATFORM="$PLATFORM" \
  --repo_env=SOURCE_DATE_EPOCH=0 \
  --repo_env=TARGET_DEVICE="$DEVICE" \
  --//build/bazel_mgk_rules:kernel_version=$KVER \
  "$TARGET"
