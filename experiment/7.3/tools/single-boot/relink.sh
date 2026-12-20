#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Internal M4 Kbuild steps. Use build-single-boot.sh as the entry point.
set -eo pipefail
lab=$(realpath "$1")
work=$(realpath "$2")
step=$3
src="$work/common"
out="$work/out"
base="$lab/gki/cache/last_build/common"
gki="$lab/bazel-bin/common/kernel_aarch64"
root=$(realpath "$(dirname "$0")/../../../..")
cmp "$base/.config" "$gki/kernel_aarch64_dot_config"
cmp "$base/certs/signing_key.x509" "$gki/signing_key.x509"
cd -P "$lab/bazel-$(basename "$lab")"
export PATH="$PWD/bazel-out/k8-opt-exec/bin/build/kernel/hermetic-tools"
source "$lab/bazel-bin/common/kernel_aarch64_env.sh"
export OUT_DIR="$out" KERNEL_DIR="$src" PATH="$PATH:/usr/bin:/bin"
kleaf_internal_eval_ldflags
kleaf_internal_eval_rust_flags
build=(make -C "$src" O="$out" ARCH=arm64 $TOOL_ARGS -j"${JOBS:-4}")
if [[ -f $lab/cache/ccache.conf ]]; then
    build+=("CC=$lab/cache/cache-clang.sh")
fi
if [[ $step == base ]]; then
    mkdir -p "$out/certs"
    cp "$base"/{.config,localversion,abi_symbollist.raw,protected_module_names_list} "$out/"
    cp "$base/certs/signing_key.pem" "$out/certs/kleaf_signing_key.pem"
    cp "$base/certs/signing_key.x509" "$out/certs/"
    "$src/scripts/config" --file "$out/.config" -e SINGLE_BOOT_LOADER -d LOCALVERSION_AUTO \
        -d INITRAMFS_FORCE --set-str MODULE_SIG_KEY certs/kleaf_signing_key.pem
    "${build[@]}" olddefconfig
    "${build[@]}" vmlinux modpost modules_prepare
elif [[ $step == image ]]; then
    if ! grep -Fxq "CONFIG_INITRAMFS_SOURCE=\"$work/initramfs.cpio.zst\"" "$out/.config"; then
        "$src/scripts/config" --file "$out/.config" --set-str INITRAMFS_SOURCE "$work/initramfs.cpio.zst"
        "${build[@]}" olddefconfig
    fi
    "${build[@]}" Image Image.lz4 modpost
else
    exit 2
fi
grep -qx CONFIG_SINGLE_BOOT_LOADER=y "$out/.config"
cmp "$out/include/config/kernel.release" "$gki/include/config/kernel.release"
cmp "$out/certs/signing_key.x509" "$gki/signing_key.x509"
test -s "$out/vmlinux.symvers"
cmp <(sort "$out/vmlinux.symvers") <(sort "$gki/vmlinux.symvers")
if [[ $step == base ]]; then
    cp "$out/vmlinux.symvers" "$out/Module.symvers"
    mkdir -p "$work/trigger"
    cp "$root/tools/single-boot/"{Makefile,single_boot_dlkm.c} "$work/trigger/"
    "${build[@]}" M="$work/trigger" modules
fi
