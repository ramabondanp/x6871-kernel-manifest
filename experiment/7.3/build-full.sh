#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Jalankan dari root Repo 7.3 pada salinan prepare-full.sh.
set -euo pipefail
source "$(dirname -- "$0")/profile.env"
[[ $# == 2 ]] || die "Pemakaian: build-full.sh SALINAN_FULL {gki|prepare|modules|objects|in-tree|link|runtime|audit}"
LAB=$(realpath "$1")
action=$2
[[ $LAB != "$WS" && $LAB != "$WS/"* && -d $LAB/common/.git && ! -L $LAB/common ]] ||
    die "Salinan common tidak valid"
# Bazel refreshes the execroot during setup. Keep Kbuild readers out
# until the new graph is ready. Serialize writes to each output tree.
exec 8>"$LAB/.full.lock"
case "$action" in
    objects|in-tree)
        flock -s 8
        exec 9>"$LAB/.$action.lock"
        flock 9
        ;;
    *) flock 8 ;;
esac
python3 "$PROFILE/tools/build/verify-manifest.py" --ws "$WS" --full
verify_full_modules "$LAB/$TREE"
cmp "$LAB/full.lock" "$PROFILE/full.lock"
series="$PROFILE/patches/common-7.3"
(cd "$series" && sha256sum -c "$LAB/SHA256SUMS")
base=$(git -C common rev-parse HEAD)
[[ $(git -C "$LAB/common" rev-parse HEAD) == "$base" ]] || die "Pin common berbeda"
(
    cd "$LAB/common"
    git diff --quiet || die "Sumber common berubah"
    [[ -z $(git ls-files -o --exclude-standard) ]] || die "File tambahan di common"
    index=$(mktemp -d "$TMPDIR/full-index.XXXXXXXX")
    trap 'rm -f "$index/index" && rmdir "$index"' EXIT
    export GIT_INDEX_FILE="$index/index"
    git read-tree "$base"
    while read -r patch; do
        [[ -z $patch || $patch == \#* ]] || git apply --cached "$series/$patch"
    done < "$series/series"
    git diff --cached --quiet "$(GIT_INDEX_FILE="$LAB/common/.git/index" git write-tree)" ||
        die "Seri patch common tidak cocok"
)
if [[ -d $LAB/build && ! -L $LAB/build ]]; then
    "$PROFILE/tools/build/compiler-cache.sh" "$LAB" check
else
    [[ ! -e $LAB/cache/ccache.conf ]] || die "Salinan Kleaf untuk ccache hilang"
    [[ -e $LAB/build ]] || ln -s "$WS/build" "$LAB/build"
    [[ $LAB/build -ef $WS/build ]] || die "Sumber build berbeda"
fi
for path in tools external MODULE.bazel prebuilts; do
    [[ -e $LAB/$path ]] || ln -s "$WS/$path" "$LAB/$path"
    [[ $LAB/$path -ef $WS/$path ]] || die "Sumber berbeda untuk $path"
done
OUT=$(realpath -m "$LAB/out_bazel_7.3")
MGK_WS="$OUT/mgk/ws"
export M2="$OUT/m2"
gki="$LAB/bazel-bin/common/kernel_aarch64"
flags=("${bazel_flags[@]}"
       "--workspace_status_command=$PROFILE/tools/build/full-stamp.sh"
       --repo_manifest="$LAB:$LAB/manifest.xml")
if [[ $action == gki ]]; then
    if [[ ${GKI_ARTIFACTS:-0} == 1 ]]; then
        GKI_TARGETS+=(//common:kernel_aarch64_gki_artifacts)
    fi
    repo manifest -r -o "$LAB/manifest.xml"
    python3 - "$LAB/manifest.xml" "$TREE" "$VENDOR_TREE" <<'PY'
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
path = Path(sys.argv[1])
doc = ET.parse(path)
for name in sys.argv[2:]:
    project, = [p for p in doc.iter("project") if p.get("path", p.get("name")) == name]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=path.parent / name, text=True)
    project.set("revision", revision.strip())
doc.write(path, encoding="utf-8")
PY
    cd "$LAB"
    export KLEAF_REPO_DIR_OVERRIDE="$LAB"
    tools/bazel --output_root="$LAB/gki" "${bazel_startup[@]}" build "${flags[@]}" \
        --config=local "${GKI_TARGETS[@]}"
    python3 "$PROFILE/tools/build/verify-gki.py" --ws "$LAB" --out "$LAB/gki" --tree "$TREE" --full
    exit 0
fi
[[ -f $LAB/manifest.xml ]] || die "Jalankan tahap gki dahulu"
if [[ $action == prepare ]]; then
    mkdir -p "$MGK_WS/build"
    for path in common external prebuilts tools vendor "$TREE"; do
        [[ -L $MGK_WS/$path ]] || ln -s "$LAB/$path" "$MGK_WS/$path"
    done
    if [[ ! -f $MGK_WS/MODULE.bazel ]]; then
        ln -s "$WS/build/kernel" "$MGK_WS/build/kernel"
        for rules in bazel_common_rules bazel_mgk_rules; do
            dest="$MGK_WS/build/$rules"
            mkdir "$dest"
            git -C "build/$rules" archive HEAD | tar -x -C "$dest"
            git -C "$dest" apply "$PROFILE/patches/$rules-7.3.patch"
        done
        cp -L MODULE.bazel "$MGK_WS/MODULE.bazel"
        printf '\ninclude("//build/bazel_mgk_rules/bzlmod:mgk_repo.MODULE.bazel")\n' >> "$MGK_WS/MODULE.bazel"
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
        tools/bazel --output_root="$OUT/mgk/out" "${bazel_startup[@]}" "$command" "${flags[@]}" \
            "${device_flags[@]}" --allow_ddk_unsafe_headers=1 \
            --user_ddk_unsafe_headers="//$TREE:mtk_use_gki_unsafe_headers" \
            --//build/bazel_mgk_rules:kernel_version="$KVER" "$@"
    }
    [[ ! -L $M2 && ! -L $M2/common && ! -L $M2/src && ! -L $M2/obj && ! -L $M2/rules ]] ||
        die "Symlink direktori output M2 tidak diizinkan"
    umask 077
    mkdir -p "$M2"
    query="let x = deps($DEVICE_TARGET) in let c = filter('[.]7[.]3[.]user_config$', \$x) in
           filter('[.]user_makefiles$', \$x) union attr(defconfig, '//', \$c)
           union attr(kconfig, '//', \$c) union attr(parent, '//', \$c)"
    mgk_bazel cquery --config=local --output=label "$query" |
        awk '{print $1}' | LC_ALL=C sort -u > "$M2/targets"
    mapfile -t targets < "$M2/targets"
    (( ${#targets[@]} )) || die "Tidak ada target modul"
    mgk_bazel build --config=local "//$TREE:$MGK.user_modules_prepare" "${targets[@]}"
    mgk_inputs "$LAB" | sha256sum > "$M2/mgk-inputs.sha256"
    mgk_base_inputs "$LAB" | sha256sum > "$M2/mgk-base.sha256"
    exit 0
fi
[[ $action == modules || $action == objects || $action == in-tree || $action == link || $action == runtime || $action == audit ]] || die "Tahap tidak dikenal"
if [[ $action == audit ]]; then
    export PATH="$WS/prebuilts/clang/host/linux-x86/clang-r596125/bin:$LAB/bazel-out/k8-opt-exec/bin/build/kernel:$PATH"
    python3 -B "$PROFILE/tools/build/objects.py" verify --full --ws "$LAB"
    extra=()
    if [[ -n ${ABI_PROVISIONAL:-} ]]; then
        extra+=(--provisional "$ABI_PROVISIONAL")
    fi
    python3 -B "$PROFILE/tools/build/verify-full.py" "$LAB" "$WS" "${extra[@]}"
    exit 0
fi

# Keep Kleaf's environment, working directory and output paths local to each stage.
kbuild_stage() (
    set -euo pipefail
    local action=$1 jobs=$2 start=$SECONDS parent_flags=${MAKEFLAGS:-}
    trap 'printf "[time] M3.%s %ds rc=%d\n" "$action" "$((SECONDS - start))" "$?" >&2' EXIT
    if [[ $action == runtime ]]; then
        python3 -B "$PROFILE/tools/build/objects.py" verify --full --ws "$LAB"
    fi
    if [[ $action == objects ]]; then
        python3 -B "$PROFILE/tools/build/objects.py" stage --full --ws "$LAB"
    fi
    if [[ $action == in-tree ]]; then
        M2="$OUT/in-tree"
        mkdir -p "$M2"
    fi
    # relinterp resolves the host musl loader relative to generated tools.
    [[ -e $M2/prebuilts ]] || ln -s "$LAB/prebuilts" "$M2/prebuilts"
    [[ $M2/prebuilts -ef $LAB/prebuilts ]] || die "Prebuilt MGK berbeda"
    cd "$MGK_WS"
    cd -P bazel-ws
    set +u
    export KLEAF_RESTORE_OUT_DIR_CMD='export COMMON_OUT_DIR="$M2"; export OUT_DIR="$M2/common"; kleaf_internal_eval_ldflags; kleaf_internal_eval_rust_flags; kleaf_internal_eval_root_kconfig'
    release=$(cat "$gki/include/config/kernel.release")
    config="$MGK_WS/bazel-bin/$TREE/$MGK.user_config"
    reuse_prepared=0
    if [[ $action == link || $action == runtime ]]; then
        # Reuse the prepared tree that compiled the external objects. Restoring
        # the archive again would overwrite the generated release header.
        cmp "$M2/common/.config" "$config/out_dir/.config"
        [[ -s $M2/obj/modules.order ]] || die "Jalankan tahap objects dahulu"
        export kleaf_do_not_rsync_out_dir_include=1
        source "$config/$MGK.user_config_setup.sh"
    elif [[ $action == objects || $action == in-tree ]] &&
         [[ -x $M2/common/scripts/mod/modpost ]] &&
         cmp -s "$M2/common/.config" "$config/out_dir/.config" &&
         grep -Fxq "#define UTS_RELEASE \"$release\"" "$M2/common/include/generated/utsrelease.h" 2>/dev/null; then
        # Keep prepared headers intact in both trees on incremental builds.
        reuse_prepared=1
        export kleaf_do_not_rsync_out_dir_include=1
        source "$config/$MGK.user_config_setup.sh"
    else
        source "$MGK_WS/bazel-bin/$TREE/$MGK.user_modules_prepare/$MGK.user_modules_prepare_setup.sh"
    fi
    for cfg in MTK_TASK_TURBO MTK_VIP_ENGINE; do
        grep -qx "CONFIG_$cfg=m" "$OUT_DIR/.config" || die "$cfg nonaktif"
    done
    grep -qx '# CONFIG_PINCTRL_MT6858 is not set' "$OUT_DIR/.config" ||
        die "Pin controller MT6858 harus nonaktif"
    grep -qx CONFIG_PINCTRL_MT6895=m "$OUT_DIR/.config" || die "MT6895 nonaktif"
    build=(make -C common O="$OUT_DIR" KERNELRELEASE="$release")
    if [[ $jobs == shared ]]; then
        # Kleaf appends its own -j. Restore the parent jobserver after sourcing it.
        [[ $parent_flags == *--jobserver-auth=* ]] || die "Jobserver M3 hilang"
        export MAKEFLAGS="$parent_flags"
    else
        build+=(-j"$jobs")
    fi
    build+=(-k ${TOOL_ARGS})
    oot=(M="$M2/src" MO="$M2/obj" "kbuild-file=$M2/rules/\$(obj)/Kbuild" KCFLAGS=-Wno-error=missing-prototypes)
    if [[ $action == link || $action == runtime ]]; then
        grep -Fxq "#define UTS_RELEASE \"$release\"" "$OUT_DIR/include/generated/utsrelease.h" ||
            die "Release objek berbeda dari GKI"
    elif (( !reuse_prepared )); then
        "${build[@]}" prepare
    fi
    if [[ $action == objects ]]; then
        "${build[@]}" "${oot[@]}" modules.order
        exit 0
    fi
    [[ -e $OUT_DIR/vmlinux ]] || ln -s "$gki/vmlinux" "$OUT_DIR/vmlinux"
    [[ $OUT_DIR/vmlinux -ef $gki/vmlinux ]] || die "vmlinux berbeda"
    if [[ $action == in-tree ]]; then
        cmp -s "$gki/vmlinux.symvers" "$OUT_DIR/vmlinux.symvers" || cp "$gki/vmlinux.symvers" "$OUT_DIR/"
        "${build[@]}" KBUILD_MIXED_TREE="$gki" modules
        cat "$gki/vmlinux.symvers" "$OUT_DIR/modules-only.symvers" > "$OUT_DIR/Module.symvers"
    else
        cmp "$OUT/in-tree/common/.config" "$OUT_DIR/.config"
        cmp "$OUT/in-tree/common/vmlinux.symvers" "$gki/vmlinux.symvers"
        cmp -s "$OUT/in-tree/common/Module.symvers" "$OUT_DIR/Module.symvers" ||
            cp "$OUT/in-tree/common/Module.symvers" "$OUT_DIR/"
        if [[ $action == runtime ]]; then
            "${build[@]}" M="$M2/device" modules
        else
            "${build[@]}" "${oot[@]}" modules
        fi
    fi
)

if [[ $action != modules ]]; then
    kbuild_stage "$action" "$JOBS"
    exit 0
fi

# Hold the exclusive lab lock across both output trees and the two consumers.
[[ ! -L $M2 && ! -L $M2/common && ! -L $OUT/in-tree && ! -L $OUT/in-tree/common ]] ||
    die "Symlink direktori output modul tidak diizinkan"
# A recursive recipe owns one slot while staging, then yields spare slots to
# either Kbuild tree. Use a pipe for compatibility with Kleaf's GNU Make 4.3.
shared_stages() (
    export -f kbuild_stage die
    export LAB PROFILE TREE MGK MGK_WS OUT M2 gki
    local status
    status=$(mktemp -d "$TMPDIR/m3-status.XXXXXXXX")
    export status
    trap 'rm -f "$status/objects" "$status/in-tree"; rmdir "$status"' EXIT
    local -a options=()
    if [[ $(make --help) == *--jobserver-style* ]]; then
        options+=(--jobserver-style=pipe)
    fi
    unset MAKEFLAGS MFLAGS MAKELEVEL
    make -rR -j"$JOBS" "${options[@]}" -f - objects in-tree <<'MAKE'
SHELL := /bin/bash
.PHONY: objects in-tree
objects in-tree:
	+@kbuild_stage $@ shared; echo $$? > "$$status/$@"
MAKE
    local step rc
    for step in objects in-tree; do
        read -r rc < "$status/$step"
        (( rc == 0 )) || exit "$rc"
    done
)
schedule=${M3_SCHED:-shared}
[[ $schedule == shared || $schedule == split || $schedule == serial ]] ||
    die "M3_SCHED harus shared, serial atau split"
if (( JOBS == 1 )) || [[ $schedule == serial ]]; then
    kbuild_stage objects "$JOBS"
    kbuild_stage in-tree "$JOBS"
elif [[ $schedule == shared ]]; then
    echo "[M3] GNU make jobserver -j$JOBS" >&2
    shared_stages
else
    tree_jobs=$((JOBS / 2))
    obj_jobs=$((JOBS - tree_jobs))
    echo "[M3] objects -j$obj_jobs, in-tree -j$tree_jobs" >&2
    kbuild_stage objects "$obj_jobs" & obj_pid=$!
    kbuild_stage in-tree "$tree_jobs" & tree_pid=$!
    # Always reap both writers, even if the first fails.
    obj_rc=0 tree_rc=0
    wait "$obj_pid" || obj_rc=$?
    wait "$tree_pid" || tree_rc=$?
    (( obj_rc == 0 )) || exit "$obj_rc"
    (( tree_rc == 0 )) || exit "$tree_rc"
fi
kbuild_stage link "$JOBS"
kbuild_stage runtime "$JOBS"
