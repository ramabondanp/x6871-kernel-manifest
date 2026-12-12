#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
source "$(dirname -- "$0")/profile.env"
[[ $# == 1 && ( $1 == gki || $1 == analyze ) ]] || die "Pemakaian: build.sh {gki|analyze}"
"$PROFILE/setup.sh"
unset KLEAF_REPO_DIR_OVERRIDE
startup=(--batch "--host_jvm_args=-Djava.io.tmpdir=$TMPDIR")
flags=(--lockfile_mode=off --jobs="$JOBS" --make_jobs="$JOBS" --config=stamp
       --repo_manifest="$WS:$OUT/m1/manifest.xml")

if [[ $1 == gki ]]; then
    tools/bazel --output_root="$OUT" "${startup[@]}" build "${flags[@]}" --config=local "${GKI_TARGETS[@]}"
    python3 "$PROFILE/verify-gki.py" --ws "$WS" --out "$OUT" --tree "$TREE"
    exit 0
fi

cd "$MGK_WS"
export KLEAF_REPO_DIR_OVERRIDE="$MGK_WS"
device_flags=(--incompatible_disallow_empty_glob=false
              --repo_env=KERNEL_VERSION=kernel-$KVER --repo_env=KERNEL_BUILD_VARIANT=user
              --repo_env="DEFCONFIG_OVERLAYS=$OVERLAYS" --repo_env=SUPPORT_PLATFORM="$PLATFORM"
              --repo_env=SOURCE_DATE_EPOCH=0 --repo_env=TARGET_DEVICE="$TARGET_DEVICE")
tools/bazel --output_root="$OUT/mgk/out" "${startup[@]}" build "${flags[@]}" \
    "${device_flags[@]}" --nobuild --allow_ddk_unsafe_headers=1 \
    --user_ddk_unsafe_headers="//$TREE:mtk_use_gki_unsafe_headers" \
    --//build/bazel_mgk_rules:kernel_version="$KVER" "$DEVICE_TARGET"
