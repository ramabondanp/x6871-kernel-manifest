#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Generate both inventories from the same source and module inputs.
set -euo pipefail

script=$(realpath -e -- "${BASH_SOURCE[0]}")
tools=${script%/*}
base= overlay=
trees=() src=() stock=() dirs=()
die() { echo "ERROR: $*" >&2; exit 1; }
while (($#)); do
    case $1 in
        -h|--help)
            echo "Pakai: $0 --base FILE.dts --overlay FILE.dts --tree DIR --src-dir DIR --stock-dir DIR"
            echo "Ulangi opsi direktori untuk beberapa sumber atau partisi. Hasil di direktori baru dalam TMPDIR."
            exit 0 ;;
    esac
    [[ -n ${2:-} && $2 != --* ]] || die "$1 memerlukan path"
    case $1 in
        --base) base=$2 ;;
        --overlay) overlay=$2 ;;
        --tree) trees+=("$2") ;;
        --src-dir) src+=("$2"); dirs+=("$1" "$2") ;;
        --stock-dir) stock+=("$2"); dirs+=("$1" "$2") ;;
        *) die "opsi tidak dikenal: $1" ;;
    esac
    shift 2
done
[[ -f $base && -f $overlay ]] || die "periksa --base dan --overlay"
(( ${#trees[@]} && ${#src[@]} && ${#stock[@]} )) || die "perlu --tree, --src-dir dan --stock-dir"
for dir in "${trees[@]}" "${src[@]}" "${stock[@]}"; do
    [[ -d $dir ]] || die "direktori tidak ditemukan: $dir"
done

tmp=${TMPDIR:-$HOME/tmp}
mkdir -p "$tmp"
out=$(mktemp -d "$tmp/x6871-dt.XXXXXXXX")
unset BASE_TSV
python3 -B "$tools/dts-devices.py" "$base" > "$out/base.tsv"
python3 -B "$tools/dts-devices.py" "$overlay" > "$out/overlay.tsv"
[[ -s $out/base.tsv && -s $out/overlay.tsv ]] || die "DTS tanpa node compatible"
cat "$out/base.tsv" "$out/overlay.tsv" > "$out/nodes.tsv"
cut -f2 "$out/nodes.tsv" | tr '|' '\n' | LC_ALL=C sort -u > "$out/compatible.txt"
python3 -B "$tools/dt-compat-map.py" "${src[@]}" "${stock[@]}" > "$out/aliases.tsv"
index=(python3 -B "$tools/compat-source-index.py" "$out/compatible.txt" "${trees[@]}")
"${index[@]}" > "$out/sources.txt"
"${index[@]}" --ext .dts,.dtsi > "$out/dtsi.txt"
python3 -B "$tools/src-to-module.py" "${trees[@]}" > "$out/modules.tsv"

table=(python3 -B "$tools/dt-device-table.py" "${dirs[@]}")
inputs=("$out/aliases.tsv" "$out/sources.txt" "$out/modules.tsv" "$out/dtsi.txt")
"${table[@]}" "$out/nodes.tsv" "${inputs[@]}" --include-inactive > "$out/all.md"
"${table[@]}" "$out/nodes.tsv" "${inputs[@]}" > "$out/active.md"
"${table[@]}" "$out/overlay.tsv" "${inputs[@]}" --base-tsv "$out/base.tsv" > "$out/overlay.md"
printf '%s\n' "$out"
