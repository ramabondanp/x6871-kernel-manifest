#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Experimental M4 only. Start in the Repo 7.3 workspace.
set -euo pipefail
umask 077
source "$(dirname "$0")/../profile.env"
[[ $# == 3 && $1 == --experimental ]] || die "Gunakan --experimental LAB_M3 TUJUAN_BARU"
lab=$(realpath "$2")
work=$(realpath -m "$3")
manifest=$(realpath "$PROFILE/../..")
[[ $work != "$WS/"* && $work != "$lab/"* && $work != "$manifest/"* ]] || die "Pisahkan output M4"
[[ ! -e "$lab/common/gki/aarch64/abi.stg" ]] || die "Tinjau ABI resmi pada pin ini"
ABI_PROVISIONAL=$(realpath "${ABI_PROVISIONAL:?Berikan STG Gerrit 4468023 PS6}")
export ABI_PROVISIONAL
echo "f0498e2f97d950ad30931896a57de0df2d85c55fa701c2055029419f682cb072  $ABI_PROVISIONAL" | sha256sum -c -
"$PROFILE/build-full.sh" "$lab" audit
exec 8>"$lab/.full.lock"
flock 8
(cd "$lab" && sha256sum -c gki/m1/SHA256SUMS)
mkdir "$work"
ln -s "$WS/prebuilts" "$work/prebuilts"
git clone --quiet --shared "$lab/common" "$work/common"
cd "$work/common"
series="$PROFILE/patches/common-7.3"
while read -r patch; do
    [[ -z $patch || $patch == \#* ]] || git apply --index "$series/$patch"
done < "$series/series"
[[ $(git write-tree) == $(git -C "$lab/common" write-tree) ]] || die "Seri M3 berbeda"
patch="$PROFILE/patches/single-boot/loader.patch"
git apply --index "$patch"
git diff --cached --check
git apply --index -R "$patch"
[[ $(git write-tree) == $(git -C "$lab/common" write-tree) ]] || die "Patch M4 tidak reversibel"
git apply --index "$patch"
cd "$WS"
"$PROFILE/tools/relink.sh" "$lab" "$work" base
"$PROFILE/tools/finish.sh" "$lab" "$work"
