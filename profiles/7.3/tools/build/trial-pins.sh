#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bangun dengan pin uji dari salinan manifest di luar repo. Dipanggil oleh
# build-kernelsu.sh --pin common=SHA|device=SHA|vendor=SHA.
set -euo pipefail
umask 077
# profile.env mengekspor batas job. Teruskan nilai asli pengguna saja.
jobs_env=(-u JOBS ${JOBS:+"JOBS=$JOBS"})
source "$(dirname "$0")/../../profile.env"
manifest=$(realpath "$PROFILE/../..")
trial=$(dirname "$WS")/manifest-uji
declare -A repos=([common]=common [device]=$TREE [vendor]=$VENDOR_TREE)
declare -A prefixes=([common]=common_ [device]= [vendor]=vendor_) pins=()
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
        *) [[ -z $out ]] || die "Berikan satu direktori output"; out=$1; shift ;;
    esac
done
out=$(realpath -m -- "${out:-../out-7.3}")
[[ $out != "$manifest" && $out != "$manifest/"* && $trial != "$manifest/"* &&
   $out != "$trial" && $out != "$trial/"* ]] || die "Pisahkan output dari manifest"
exec 7<"$WS/toolchain"
flock -n 7 || die "Build dengan pin uji lain masih berjalan"
[[ ! -d $out ]] || flock -n "$out" true || die "Output sedang digunakan"
[[ ! -L $trial && ( ! -e $trial || -f $trial/.x6871-manifest-uji ) ]] ||
    die "$trial bukan salinan uji milik skrip ini"
rm -rf -- "$trial"
mkdir -- "$trial"
touch "$trial/.x6871-manifest-uji"
git -C "$manifest" ls-files -z --cached --others --exclude-standard |
    tar -C "$manifest" --null -T - --ignore-failed-read -c | tar -C "$trial" -x
profile=$trial/profiles/7.3
for name in "${!pins[@]}"; do
    repo=$WS/${repos[$name]} commit=${pins[$name]} prefix=${prefixes[$name]}
    fetch_commit "$repo" "$(git -C "$repo" remote get-url alps)" "$commit"
    tree=$(git -C "$repo" rev-parse "$commit^{tree}")
    sed -i -E "s/^${prefix}commit=.*/${prefix}commit=$commit/; s/^${prefix}tree=.*/${prefix}tree=$tree/" \
        "$profile/full.lock"
    echo "[pin] $name=$commit" >&2
done
env "${jobs_env[@]}" "$profile/build-kernelsu.sh" "${args[@]}" "$out" 7<&-
