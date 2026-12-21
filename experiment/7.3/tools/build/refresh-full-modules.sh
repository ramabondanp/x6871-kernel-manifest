#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Perbarui salinan modul pada lab full yang ada tanpa membangun ulang GKI.
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
[[ $# == 1 || ( $# == 2 && $2 == --sources-only ) ]] ||
    die "Pemakaian: refresh-full-modules.sh LAB_FULL [--sources-only]"
lab=$(realpath "$1")
[[ $lab != "$WS/"* && $lab != "$WS" && -d $lab/common/.git && ! -L $lab/common ]] ||
    die "Salinan full tidak valid: $lab"
[[ -f $lab/full.lock && -f $lab/revisions ]] || die "Lab belum lengkap"
if [[ ${2:-} != --sources-only || ! -f $lab/.source-ready ]]; then
    [[ -f $lab/manifest.xml && -f $lab/bazel-bin/common/kernel_aarch64/Module.symvers ]] ||
        die "Keluaran GKI belum ada di $lab"
fi
exec 8>"$lab/.full.lock"
flock 8
for path in "$TREE" "$VENDOR_TREE"; do
    [[ -z $(git -C "$lab/$path" status --porcelain) ]] ||
        die "Sumber kotor di $lab/$path"
done
[[ $(git -C "$lab/common" rev-parse HEAD) == $(git -C common rev-parse HEAD) ]] ||
    die "Pin common berubah; buat lab baru dengan prepare-full.sh"
series="$PROFILE/patches/common-7.3"
(cd "$series" && sha256sum -c --quiet "$lab/SHA256SUMS") ||
    die "Seri patch common berubah; buat lab baru dengan prepare-full.sh"

checkout_module() {
    local path=$1 prefix=$2 source_repo="$WS/$1" commit tree
    commit=$(sed -n "s/^${prefix}commit=//p" "$PROFILE/full.lock")
    tree=$(sed -n "s/^${prefix}tree=//p" "$PROFILE/full.lock")
    [[ -n $commit && -n $tree ]] || die "Pin $path tidak lengkap"
    if ! git -C "$lab/$path" cat-file -e "$commit^{commit}" 2>/dev/null; then
        if ! git -C "$source_repo" cat-file -e "$commit^{commit}" 2>/dev/null; then
            source_repo=$(git -C "$source_repo" remote get-url alps)
        fi
        git -C "$lab/$path" fetch -q --no-tags --depth=1 "$source_repo" "$commit"
    fi
    git -C "$lab/$path" checkout -q --detach "$commit"
    [[ $(git -C "$lab/$path" rev-parse HEAD) == "$commit" &&
       $(git -C "$lab/$path" rev-parse 'HEAD^{tree}') == "$tree" ]] ||
        die "Commit atau tree $path berbeda dari full.lock"
    [[ -z $(git -C "$lab/$path" status --porcelain) ]] ||
        die "Sumber kotor di $lab/$path"
}

checkout_module "$TREE" ""
checkout_module "$VENDOR_TREE" vendor_
cp "$PROFILE/full.lock" "$lab/full.lock"
{
    git -C "$lab/common" rev-parse HEAD
    git -C "$lab/$TREE" rev-parse HEAD
    git -C "$lab/$VENDOR_TREE" rev-parse HEAD
} > "$lab/revisions"
if [[ ${2:-} == --sources-only && -f $lab/.source-ready ]]; then exit 0; fi
python3 - "$lab" "$TREE" "$VENDOR_TREE" <<'PY'
from pathlib import Path
import re
import subprocess
import sys

lab = Path(sys.argv[1])
manifest = lab / "manifest.xml"
text = manifest.read_text()
for path in sys.argv[2:]:
    revision = subprocess.check_output(
        ["git", "-C", str(lab / path), "rev-parse", "HEAD"], text=True
    ).strip()
    pattern = re.compile(
        r'(<project [^>]*path="' + re.escape(path) + r'"[^>]*revision=")[0-9a-f]{40}(")'
    )
    text, count = pattern.subn(lambda m: m.group(1) + revision + m.group(2), text)
    if count != 1:
        raise SystemExit(f"project {path} tidak ditemukan atau tidak tunggal di manifest.xml")
manifest.write_text(text)
PY
# Defer graph changes to the next full invocation.
if [[ ${2:-} == --sources-only ]]; then exit 0; fi
m2="$lab/out_bazel_7.3/m2"
[[ -f $m2/mgk-inputs.sha256 ]] ||
    die "Rekaman input MGK belum ada, gunakan lab baru"

# Existing labs without compiler caching can keep their GKI and prepared
# MGK graph across the two scheduler revisions. Only accept known pairs of
# scripts. A new edit to either file must invalidate the exception.
matches_mgk() {
    local inputs=$1 record=$2 previous
    local profile=b3a91df6d40803c0408f4b26d9dc82cce3763180e807a52d97f072fdee8c320b
    local builder=de7f9156a3cc2fe1855bd5382b0c13a345f0fde9de0f01d4c8535ded49923011
    local prior_profile=f3389fa66cdb79bc7cc77452ca768de501b391bdf383a8a009535a77a030a238
    "$inputs" "$lab" | sha256sum | cmp -s - "$record" && return 0
    [[ ! -e $lab/cache/ccache.conf ]] || return 1
    for previous in 312dd3e91755a0d33e4938ec43d29141fbd82f7baa9e05d118e5b0956dc8e784 \
                    b1fb35cfc8a92ae16ca80fc9ad31b841260ccc1ffd13cdd3d49041f8599084e7; do
        "$inputs" "$lab" | sed -e "s/^$profile  profile[.]env$/$prior_profile  profile.env/" \
            -e "s/^$builder  build-full[.]sh$/$previous  build-full.sh/" |
            sha256sum | cmp -s - "$record" && return 0
    done
    return 1
}

if [[ ! -f $m2/mgk-base.sha256 ]]; then
    matches_mgk mgk_inputs "$m2/mgk-inputs.sha256" ||
        die "Input MGK berubah atau belum tercatat, gunakan lab baru"
    mgk_base_inputs "$lab" | sha256sum > "$m2/mgk-base.sha256"
fi
matches_mgk mgk_base_inputs "$m2/mgk-base.sha256" ||
    die "Konfigurasi atau patch MGK berubah, gunakan lab baru"
if ! matches_mgk mgk_inputs "$m2/mgk-inputs.sha256"; then
    echo "Graf modul berubah; menyiapkan ulang graf dan aturan DDK"
    exec 8>&-
    "$PROFILE/build-full.sh" "$lab" prepare
fi
echo "Lab $lab diselaraskan ke $(sed -n 's/^commit=//p' "$lab/full.lock")" \
     "dan $(sed -n 's/^vendor_commit=//p' "$lab/full.lock")"
echo "Lanjutkan: build-full.sh $lab modules," \
     "lalu Single Boot dan audit-m5.sh --local."
