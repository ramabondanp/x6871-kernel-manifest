#!/bin/bash
# Build kernel_device_modules-<KVER> (default DEVICE=x6871, KVER=6.18).
# Jalankan dari root workspace kernel.
#
#   ./build.sh                              # user, device=x6871, KVER=6.18
#   DEVICE=x6871 ./build.sh user            # eksplisit memilih profil perangkat
#   ./build.sh gki                          # build lokal boot-lz4.img + system_dlkm 6.18
#   ./build.sh userdebug                    # userdebug, device=x6871
#   KVER=6.12 ./build.sh user               # profil arsip 6.12 (frozen)
#
# Profil perangkat 6.18 dibaca dari devices/<DEVICE>/device.env (PLATFORM,
# OVERLAYS, dll.) dan dapat di-override lewat variabel lingkungan.
# Allowlist modul OOT berasal dari kernel/kleaf/devices/registry.bzl sesuai
# TARGET_DEVICE. Lihat docs/guides/BUILD.md.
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

[ -x tools/bazel ] || { echo "ERROR: jalankan dari root workspace kernel (tools/bazel tidak ada)"; exit 1; }

HERE=$(cd -- "$(dirname -- "$0")" && pwd)
KVER=${KVER:-6.18}
KCODE=64_k6${KVER#6.}
TREE=kernel_device_modules-$KVER
VARIANT=${1:-user}
DEVICE=${DEVICE:-x6871}

USER_PLATFORM_SET=${PLATFORM+1}
USER_PLATFORM=${PLATFORM:-}
USER_OVERLAYS_SET=${OVERLAYS+1}
USER_OVERLAYS=${OVERLAYS:-}

if [ "$KVER" = "6.18" ]; then
  DEV_ENV="$HERE/devices/$DEVICE/device.env"
  [ -f "$DEV_ENV" ] || { echo "ERROR: profil perangkat tidak ditemukan: $DEV_ENV" >&2; exit 1; }
  # shellcheck disable=SC1090
  source "$DEV_ENV"
else
  PLATFORM=mt6895
  OVERLAYS="entry_level_legacy.config X6871.config"
fi

[ -n "$USER_PLATFORM_SET" ] && PLATFORM="$USER_PLATFORM"
[ -n "$USER_OVERLAYS_SET" ] && OVERLAYS="$USER_OVERLAYS"

# Jangan pakai /tmp. Override dengan TMPDIR=... kalau perlu.
export TMPDIR=${TMPDIR:-$PWD/../tmp}
mkdir -p "$TMPDIR"

TARGET="//$TREE:mgk_${KCODE}_customer_modules_install.${VARIANT}"
OUT=${OUT_DIR:-$PWD/out_bazel}

export BAZEL_DO_NOT_DETECT_CPP_TOOLCHAIN=1

if [ "$VARIANT" = "gki" ]; then
  [ "$KVER" = "6.18" ] || { echo "ERROR: mode gki hanya untuk KVER=6.18" >&2; exit 1; }
  echo "kernel  : $KVER (common GKI images)"
  echo "targets : //common:kernel_aarch64_gki_artifacts //common:kernel_aarch64_system_dlkm_image"
  [ -n "${LOCALVERSION_SUFFIX:-}" ] && echo "suffix  : $LOCALVERSION_SUFFIX"
  exec tools/bazel --output_user_root="$OUT" build \
    --config=stamp \
    --repo_manifest="$PWD/$TREE/fake_manifest.xml" \
    //common:kernel_aarch64_gki_artifacts \
    //common:kernel_aarch64_system_dlkm_image
fi

EXTRA_REPO_ENV=()
if [ "$KVER" = "6.18" ]; then
  EXTRA_REPO_ENV+=(--repo_env=TARGET_DEVICE="$DEVICE")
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
  "${EXTRA_REPO_ENV[@]}" \
  --//build/bazel_mgk_rules:kernel_version=$KVER \
  "$TARGET"
