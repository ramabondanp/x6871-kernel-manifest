# SPDX-License-Identifier: GPL-2.0-only
# Lingkungan Kbuild untuk semua tahap. Kbuild tidak melacak semua nilainya,
# jadi perubahan di sini memerlukan lab baru.
WS=${WS:-$(pwd -P)}
export PATH="$WS/toolchain/bin:$PATH" LIBCLANG_PATH="$WS/toolchain/lib"
export ARCH=arm64 LC_ALL=C TZ=UTC PYTHONDONTWRITEBYTECODE=1
export KCFLAGS=-D__ANDROID_COMMON_KERNEL__ KBUILD_GENDWARFKSYMS_STABLE=1
# Android memakai versi rustc tetap agar CRC simbol Rust tidak ikut nama build.
export RUSTC_FORCE_RUSTC_VERSION=rustc-android
export KBUILD_BUILD_USER=rama982 KBUILD_BUILD_HOST=build-host KBUILD_BUILD_VERSION=1
unset MAKEFLAGS MFLAGS PROCMACROLDFLAGS KCONFIG_EXT_PREFIX KBUILD_MIXED_TREE
TOOL_ARGS=(LLVM=1 DEPMOD=depmod)
if [[ ${USE_CCACHE:-0} == 1 ]]; then
    export CCACHE_DIR="${CCACHE_DIR:-$(dirname "$WS")/ccache}"
    TOOL_ARGS+=("CC=ccache clang")
fi
