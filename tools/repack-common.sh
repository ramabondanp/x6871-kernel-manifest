# SPDX-License-Identifier: GPL-2.0-only
# Shared by the stable vendor_boot and DLKM repackers after option parsing.

check_repack_profile() {
    [[ $KVER != 6.12 ]] || die "KVER=6.12 sudah diarsipkan (commit 03bc2bf)"
    [[ $KVER == 6.18 ]] || die "KVER=$KVER tidak didukung, repack ini hanya untuk 6.18"
    if [[ -n $STAGING ]]; then
        local path
        path=$(realpath -m -- "$STAGING") || die "path staging tidak valid: $STAGING"
        [[ ${path##*/} == "$KVER".* ]] || die "staging harus untuk $KVER: $path"
    fi
}

resolve_repack_staging() {
    local candidate
    local target="kernel_device_modules-$KVER/mgk_${KCODE}_customer_modules_install.user"
    if [[ -z $STAGING ]]; then
        for candidate in "$KERNEL_ROOT"/out_bazel/*/execroot/_main/bazel-out/*/bin/"$target/staging/lib/modules/$KVER".*; do
            if [[ -d $candidate && ( -z $STAGING || $candidate -nt $STAGING ) ]]; then
                STAGING=$candidate
            fi
        done
    fi
    [[ -d $STAGING ]] || die "staging hasil build tidak ditemukan: $STAGING"
    STAGING=$(realpath -e -- "$STAGING")
    check_repack_profile
}
