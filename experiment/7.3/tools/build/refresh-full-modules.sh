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
# Selaraskan checkout common lab ke pin manifest aktif. Perubahan pin
# kecil memakai jalur inkremental ini; perubahan konfigurasi tetap
# dipaksa reset oleh output.py (kunci tanpa pin).
pinNow=$(python3 "$PROFILE/tools/build/verify-manifest.py" --common-pin) ||
    die "Pin common tidak valid"
if [[ $(git -C "$lab/common" rev-parse HEAD) != "$pinNow" ]]; then
    if [[ -d $lab/single_boot ]]; then
        python3 -B "$PROFILE/tools/single-boot/reuse.py" detach "$lab" ||
            die "Gagal melepas seri pilot untuk ganti pin"
    fi
    if ! git -C "$lab/common" cat-file -e "$pinNow^{commit}" 2>/dev/null; then
        git -C "$lab/common" fetch -q --no-tags --depth=1 "$WS/common" "$pinNow" ||
            git -C "$lab/common" fetch -q --no-tags --depth=1 \
                "$(git -C "$lab/common" remote get-url alps)" "$pinNow"
    fi
    git -C "$lab/common" checkout -q --detach "$pinNow"
    [[ $(git -C "$lab/common" rev-parse HEAD) == "$pinNow" ]] ||
        die "Checkout lab/common tidak cocok dengan pin baru"
    rm -f "$lab/gki/m1/relink.json"
    rm -rf "$lab/gki/m1/baseline"
    rm -f "$lab/gki/m1/commands.log"
    if [[ -d $lab/single_boot ]]; then
        python3 -B "$PROFILE/tools/single-boot/reuse.py" attach "$lab" ||
            die "Seri pilot tidak dapat dipasang pada pin baru"
    fi
    (cd "$PROFILE" && sha256sum local_manifest-7.3.xml) > "$lab/SHA256SUMS"
    echo "Pin common lab diselaraskan ke $pinNow"
fi
verify_full_common "$lab"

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
# Jalur sources-only tidak membangun GKI; pin yang baru diselaraskan
# di atas tetap menunggu build penuh berikutnya (butir 5 kontrak di
# bawah hanya berlaku untuk invocation penuh).
if [[ ${2:-} == --sources-only ]]; then exit 0; fi
m2="$lab/out_bazel_7.3/m2"
[[ -f $m2/mgk-inputs.sha256 ]] ||
    die "Rekaman input MGK belum ada, gunakan lab baru"

matches_mgk() {
    "$1" "$lab" | sha256sum | cmp -s - "$2"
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
# Pin common berubah: Bazel hanya membangun ulang target yang terdampak
# (objek lain di-reuse dari cache lab), bukan clean penuh.
if [[ $(git -C "$lab/common" rev-parse HEAD) == "$pinNow" &&
      ! -f "$lab/gki/m1/relink.json" && -d "$lab/single_boot" ]]; then
    echo "Membangun ulang GKI inkremental untuk pin common baru"
    exec 8>&-
    "$PROFILE/build-full.sh" "$lab" gki
fi
echo "Lab $lab diselaraskan ke $(sed -n 's/^commit=//p' "$lab/full.lock")" \
     "dan $(sed -n 's/^vendor_commit=//p' "$lab/full.lock")"
echo "Lanjutkan: build-full.sh $lab modules," \
     "lalu Single Boot dan audit-m5.sh --local."
