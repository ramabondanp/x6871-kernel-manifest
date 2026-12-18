#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Perbarui salinan modul pada lab full yang ada tanpa membangun ulang GKI.
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
[[ $# == 1 ]] || die "Pemakaian: refresh-full-modules.sh LAB_FULL"
lab=$(realpath "$1")
[[ $lab != "$WS/"* && $lab != "$WS" && -d $lab/common/.git && ! -L $lab/common ]] ||
    die "Salinan full tidak valid: $lab"
[[ -f $lab/full.lock && -f $lab/manifest.xml && -f $lab/revisions ]] ||
    die "Lab belum lengkap; jalankan tahap gki dahulu"
[[ -f $lab/bazel-bin/common/kernel_aarch64/Module.symvers ]] ||
    die "Keluaran GKI belum ada di $lab"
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
m2="$lab/out_bazel_7.3/m2"
[[ -f $m2/mgk-inputs.sha256 ]] ||
    die "Rekaman input MGK belum ada, gunakan lab baru"
if [[ ! -f $m2/mgk-base.sha256 ]]; then
    mgk_inputs "$lab" | sha256sum | cmp - "$m2/mgk-inputs.sha256" ||
        die "Input MGK berubah atau belum tercatat, gunakan lab baru"
    mgk_base_inputs "$lab" | sha256sum > "$m2/mgk-base.sha256"
fi
mgk_base_inputs "$lab" | sha256sum | cmp - "$m2/mgk-base.sha256" ||
    die "Konfigurasi atau patch MGK berubah, gunakan lab baru"
if ! mgk_inputs "$lab" | sha256sum | cmp - "$m2/mgk-inputs.sha256"; then
    echo "Graf modul berubah; menyiapkan ulang graf dan aturan DDK"
    exec 8>&-
    "$PROFILE/build-full.sh" "$lab" prepare
fi
echo "Lab $lab diselaraskan ke $(sed -n 's/^commit=//p' "$lab/full.lock")" \
     "dan $(sed -n 's/^vendor_commit=//p' "$lab/full.lock")"
echo "Lanjutkan: build-full.sh $lab {objects|in-tree|link|runtime}," \
     "lalu Single Boot dan audit-m5.sh --local."
