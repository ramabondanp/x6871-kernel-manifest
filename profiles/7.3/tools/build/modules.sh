#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bangun modul MTK dari common serta modul device dan vendor X6871.
set -euo pipefail
source "$(dirname "$0")/../common.sh"
[[ $# == 1 ]] || die "Pemakaian: modules.sh LAB"
LAB=$(realpath "$1")
exec 8>>"$LAB/.full.lock"
flock 8
verify_lab "$LAB"
[[ $(cat "$LAB/.kernel-key" 2>/dev/null) == "$(kernel_key)" ]] || die "Kernel belum sesuai pin, jalankan tahap kernel dahulu"
rm -f "$LAB/.modules-done"
gki=$LAB/gki
mgk=$LAB/mgk
out=$LAB/modules
device=$LAB/$TREE
vendor=$LAB/$VENDOR_TREE
export KCONFIG_EXT_PREFIX=$device/
release=$(cat "$gki/include/config/kernel.release")
mkdir -p "$mgk" "$out"/{src,obj,rules,cfg}

# Konfigurasi khusus satu modul memakai Kconfig induk ditambah Kconfig modul itu.
module_config() {
    local dir=$out/cfg/$1 defconfig=$2
    shift 2
    mkdir -p "$dir"
    cp -u "$mgk/mtk_signing_key.pem" "$dir/"
    { cat "$mgk/Kconfig"; printf 'source "%s"\n' "$@"; } | update "$dir/Kconfig"
    cat "$mgk/.config" "$defconfig" | configure "$dir" syncconfig
}
config() {
    local configs=$device/kernel/configs mali=$vendor/gpu/gpu_mali/mali_avalon/a16w
    local gps=$vendor/connectivity/gps/data_link/plat/v050 external name
    external='source "$(KCONFIG_EXT_PREFIX)Kconfig.ext"'
    sed 's/-g.*//' "$LAB/kernel/localversion" | update "$mgk/localversion"
    cp -u "$device/certs/mtk_signing_key.pem" "$mgk/"
    # Kconfig device dibaca terakhir agar dapat memakai simbol dari common.
    { grep -vxF "$external" "$LAB/common/Kconfig"; echo "$external"; } | update "$mgk/Kconfig"
    {
        cat "$LAB/common/arch/arm64/configs/gki_defconfig" \
            "$device/arch/arm64/configs/mgk_64_k73_defconfig"
        for name in $OVERLAYS sign.config; do cat "$configs/$name"; done
        echo 'CONFIG_MODULE_SIG_PROTECT_LIST=""'
        echo 'CONFIG_MODULE_SIG_KEY="mtk_signing_key.pem"'
    } | configure "$mgk"
    for name in MTK_TASK_TURBO MTK_VIP_ENGINE PINCTRL_MT6895; do
        grep -qx "CONFIG_$name=m" "$mgk/.config" || die "$name nonaktif"
    done
    grep -qx '# CONFIG_PINCTRL_MT6858 is not set' "$mgk/.config" ||
        die "Pin controller MT6858 harus nonaktif"
    module_config gps_drv_dl_v050 "$gps/defconfig" "$gps/kconfig"
    for name in mgm prot_alloc; do
        module_config "mali_${name}_mt6895_a16w" "$mali/config/fragment/base.fragment" \
            "$mali/drivers/base/arm/Kconfig"
    done
    # Kconfig platform dan tests Mali memakai prefix yang tidak diatur di sini.
    grep -v MALI_KCONFIG_EXT_PREFIX "$mali/drivers/gpu/arm/midgard/Kconfig" |
        update "$out/cfg/midgard.kconfig"
    cat "$mali"/config/fragment/{midgard,mt6895,real_hw}.fragment | update "$out/cfg/midgard.fragment"
    module_config mali_kbase_mt6895_a16w "$out/cfg/midgard.fragment" \
        "$out/cfg/midgard.kconfig" "$mali/drivers/gpu/arm/midgard/MTK_Kconfig"
}
mgk_make() { kmake "$mgk" KERNELRELEASE="$release" "$@"; }
# Tanpa define ACK dari env.sh. Driver Mali memilih jalur mmap lain bila ada define itu.
oot_make() {
    mgk_make M="$out/src" MO="$out/obj" "kbuild-file=$out/rules/\$(obj)/Kbuild" \
        KCFLAGS="-ffile-prefix-map=$LAB/= -Wno-error=missing-prototypes" "$@"
}
in_tree() {
    mgk_make modules_prepare
    ln -sfn "$gki/vmlinux" "$mgk/vmlinux"
    update "$mgk/vmlinux.symvers" < "$gki/vmlinux.symvers"
    mgk_make KBUILD_MIXED_TREE="$LAB/kernel" modules
    cat "$gki/vmlinux.symvers" "$mgk/modules-only.symvers" | update "$mgk/Module.symvers"
}
timed_step modules.config config
timed_step modules.rules python3 -B "$PROFILE/tools/build/module_rules.py" "$LAB" "$out"
timed_step modules.in-tree in_tree
timed_step modules.objects oot_make modules.order
timed_step modules.link oot_make modules
# Hanya objek yang dipakai X6871 yang ditautkan ulang untuk dikemas.
python3 -B "$PROFILE/tools/build/objects.py" "$LAB"
timed_step modules.runtime mgk_make M="$out/device" modules
cp "$LAB/revisions" "$LAB/.modules-done"
