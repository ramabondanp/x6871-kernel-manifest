#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bangun dengan pin uji dari salinan manifest di luar repo. Dipanggil oleh
# build-kernelsu.sh --pin common=SHA|device=SHA|vendor=SHA.
set -euo pipefail
umask 077
# profile.env mengekspor batas job. Teruskan nilai asli pengguna saja.
jobs_env=(-u JOBS -u BAZEL_JOBS ${JOBS:+"JOBS=$JOBS"} ${BAZEL_JOBS:+"BAZEL_JOBS=$BAZEL_JOBS"})
source "$(dirname "$0")/../../profile.env"
manifest=$(realpath "$PROFILE/../..")
trial=$(dirname "$WS")/manifest-uji
saved=$trial/.restore
active=$WS/.repo/local_manifests/x6871-7.3.xml

declare -A repos=([common]=common [device]=$TREE [vendor]=$VENDOR_TREE) pins=()
args=() out=
while (( $# )); do
    case $1 in
        --pin)
            [[ ${2:-} =~ ^(common|device|vendor)=([0-9a-f]{40})$ ]] ||
                die "Gunakan --pin common|device|vendor=SHA lengkap"
            [[ -z ${pins[${BASH_REMATCH[1]}]:-} ]] || die "Pin ${BASH_REMATCH[1]} ditulis dua kali"
            pins[${BASH_REMATCH[1]}]=${BASH_REMATCH[2]}
            shift 2
            ;;
        -*) args+=("$1"); shift ;;
        *) [[ -z $out ]] || die "Pin uji hanya untuk mode satu output"; out=$1; shift ;;
    esac
done
out=$(realpath -m -- "${out:-../out-7.3}")
[[ $out != "$manifest" && $out != "$manifest/"* && $trial != "$manifest/"* &&
   $out != "$trial" && $out != "$trial/"* ]] || die "Pisahkan output dari manifest"

exec 7<"$WS/.repo"
flock -n 7 || die "Build dengan pin uji lain masih berjalan"
[[ ! -d $out ]] || flock -n "$out" true || die "Output sedang digunakan"

# Kembalikan HEAD dan XML workspace. Juga dipakai setelah proses terputus.
restore() {
    local path head rc=0
    [[ -f $saved ]] || return 0
    while read -r path head; do
        git -C "$WS/$path" checkout -q $([[ $head =~ ^[0-9a-f]{40}$ ]] && echo --detach) "$head" || rc=1
    done < "$saved"
    cp "$trial/.active.xml" "$active" || rc=1
    (( rc )) && { echo "Workspace belum pulih, periksa $saved" >&2; return 1; }
    rm -f "$saved"
    echo "[pin] Workspace dikembalikan ke pin semula" >&2
}

[[ ! -L $trial && ( ! -e $trial || -f $trial/.x6871-manifest-uji ) ]] ||
    die "$trial bukan salinan uji milik skrip ini"
restore
for name in "${!pins[@]}"; do
    repo=$WS/${repos[$name]}
    [[ -z $(git -C "$repo" status --porcelain) ]] || die "Sumber $name belum bersih di $repo"
    if ! git -C "$repo" cat-file -e "${pins[$name]}^{commit}" 2>/dev/null; then
        depth=()
        [[ $(git -C "$repo" rev-parse --is-shallow-repository) == false ]] || depth=(--depth=1)
        git -C "$repo" fetch -q --no-tags "${depth[@]}" alps "${pins[$name]}" ||
            die "Commit $name ${pins[$name]} tidak ada di workspace atau remote"
    fi
done

rm -rf -- "$trial"
mkdir -- "$trial"
touch "$trial/.x6871-manifest-uji"
git -C "$manifest" ls-files -z --cached --others --exclude-standard |
    tar -C "$manifest" --null -T - -c | tar -C "$trial" -x
profile=$trial/experiment/7.3
for name in "${!pins[@]}"; do
    pin=${pins[$name]}
    if [[ $name == common ]]; then
        python3 - "$profile/local_manifest-7.3.xml" "$pin" <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
text, count = re.subn(r'(<project\s+[^>]*?\bpath="common"[^>]*?\brevision=")[0-9a-f]{40}(")',
                      rf"\g<1>{sys.argv[2]}\2", path.read_text())
if count != 1:
    raise SystemExit("Pin common tidak tunggal")
path.write_text(text)
PY
    else
        prefix=
        [[ $name == device ]] || prefix=vendor_
        tree=$(git -C "$WS/${repos[$name]}" rev-parse "$pin^{tree}")
        sed -i -E "s/^${prefix}commit=.*/${prefix}commit=$pin/; s/^${prefix}tree=.*/${prefix}tree=$tree/" \
            "$profile/full.lock"
    fi
done

cp "$active" "$trial/.active.xml"
for name in "${!pins[@]}"; do
    repo=$WS/${repos[$name]}
    echo "${repos[$name]} $(git -C "$repo" symbolic-ref -q --short HEAD || git -C "$repo" rev-parse HEAD)"
done > "$saved.new"
mv "$saved.new" "$saved"
trap restore EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP
cp "$profile/local_manifest-7.3.xml" "$active"
for name in "${!pins[@]}"; do
    git -C "$WS/${repos[$name]}" checkout -q --detach "${pins[$name]}"
    echo "[pin] $name=${pins[$name]}" >&2
done
env "${jobs_env[@]}" "$profile/build-kernelsu.sh" "${args[@]}" "$out" 7<&-
