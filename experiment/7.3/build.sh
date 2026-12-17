#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
source "$(dirname -- "$0")/profile.env"
[[ $# == 1 && ( $1 == gki || $1 == stg || $1 == analyze || $1 == objects ) ]] || die "Pemakaian: build.sh {gki|stg|analyze|objects}"
"$PROFILE/setup.sh"
unset KLEAF_REPO_DIR_OVERRIDE
startup=(--batch "--host_jvm_args=-Djava.io.tmpdir=$TMPDIR")
flags=(--lockfile_mode=off --jobs="$JOBS" --make_jobs="$JOBS" --config=stamp
       --repo_manifest="$WS:$OUT/m1/manifest.xml")

if [[ $1 == gki ]]; then
    tools/bazel --output_root="$OUT" "${startup[@]}" build "${flags[@]}" --config=local "${GKI_TARGETS[@]}"
    python3 "$PROFILE/tools/build/verify-gki.py" --ws "$WS" --out "$OUT" --tree "$TREE"
    exit 0
fi

if [[ $1 == stg ]]; then
    tools/bazel --output_root="$OUT" "${startup[@]}" build "${flags[@]}" --config=local \
        @stg//:stg @stg//:stgdiff
    exit 0
fi

cd "$MGK_WS"
export KLEAF_REPO_DIR_OVERRIDE="$MGK_WS"
device_flags=(--incompatible_disallow_empty_glob=false
              --repo_env=KERNEL_VERSION=kernel-$KVER --repo_env=KERNEL_BUILD_VARIANT=user
              --repo_env="DEFCONFIG_OVERLAYS=$OVERLAYS" --repo_env=SUPPORT_PLATFORM="$PLATFORM"
              --repo_env=SOURCE_DATE_EPOCH=0 --repo_env=TARGET_DEVICE="$TARGET_DEVICE")
mgk_bazel() {
    local command=$1
    shift
    tools/bazel --output_root="$OUT/mgk/out" "${startup[@]}" "$command" "${flags[@]}" \
        "${device_flags[@]}" --allow_ddk_unsafe_headers=1 \
        --user_ddk_unsafe_headers="//$TREE:mtk_use_gki_unsafe_headers" \
        --//build/bazel_mgk_rules:kernel_version="$KVER" "$@"
}

if [[ $1 == analyze ]]; then
    mgk_bazel build --nobuild "$DEVICE_TARGET"
    exit 0
fi

# Pilih aturan yang benar-benar ada di graf user, termasuk konfigurasi
# per modul. Target DDK lengkap juga akan memicu modpost dan build GKI.
export M2="$OUT/m2"
[[ ! -L $M2 && ! -L $M2/common && ! -L $M2/src && ! -L $M2/obj && ! -L $M2/rules ]] ||
    die "Symlink direktori output M2 tidak diizinkan"
umask 077
mkdir -p "$M2"
(cd "$WS" && sha256sum -c "$OUT/m1/SHA256SUMS")
query="let x = deps($DEVICE_TARGET) in let c = filter('[.]7[.]3[.]user_config$', \$x) in
       filter('[.]user_makefiles$', \$x) union attr(defconfig, '//', \$c)
       union attr(kconfig, '//', \$c) union attr(parent, '//', \$c)"
mgk_bazel cquery --config=local --output=label "$query" |
    awk '{print $1}' | LC_ALL=C sort -u > "$M2/targets"
mapfile -t targets < "$M2/targets"
(( ${#targets[@]} )) || die "Tidak ada target modul"
mgk_bazel build --config=local "//$TREE:$MGK.user_modules_prepare" "${targets[@]}"
python3 -B "$PROFILE/tools/build/objects.py" stage --ws "$WS"

# Pulihkan lingkungan hermetik Kleaf hanya di dalam subshell. Kbuild
# menulis semua objek melalui MO dan berhenti sebelum modpost.
(
    cd -P bazel-ws
    set +u
    export KLEAF_RESTORE_OUT_DIR_CMD='export COMMON_OUT_DIR="$M2"; export OUT_DIR="$M2/common"; kleaf_internal_eval_ldflags; kleaf_internal_eval_rust_flags; kleaf_internal_eval_root_kconfig'
    source "$MGK_WS/bazel-bin/$TREE/$MGK.user_modules_prepare/$MGK.user_modules_prepare_setup.sh"
    grep -qx '# CONFIG_MTK_IRQ_MONITOR is not set' "$OUT_DIR/.config"
    # Seperti profil stabil, pertahankan diagnostik prototipe vendor lama.
    make -C common O="$OUT_DIR" M="$M2/src" MO="$M2/obj" \
        "kbuild-file=$M2/rules/\$(obj)/Kbuild" -j"$JOBS" -k ${TOOL_ARGS} \
        KCFLAGS=-Wno-error=missing-prototypes modules.order
)
python3 -B "$PROFILE/tools/build/objects.py" verify --ws "$WS"
