#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Jalankan fungsi asli dengan antrean tiruan. Argumen kedua opsional untuk uji banding.
set -euo pipefail
if (( $# < 1 || $# > 2 )); then
	echo "Pemakaian: $0 DEVICE [DEVICE_LAMA]" >&2
	exit 2
fi
dir=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d "${TMPDIR:?Tentukan TMPDIR}/trans-balance.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT

source_file() {
	local device=$1
	if [[ -d $device/kernel_device_modules-7.3 ]]; then
		device=$device/kernel_device_modules-7.3
	fi
	echo "$device/drivers/misc/mediatek/sched/trans/balance.c"
}

pick='/^static struct task_struct \*ux_pick(/,/^}/p'
sed -n -e '/^static void ux_enqueue(/,/^}/p' -e '/^static bool ux_source(/,/^}/p' \
	-e "$pick" "$(source_file "$1")" >"$tmp/balance.inc"
if [[ $# == 2 ]]; then
	sed -n "$pick" "$(source_file "$2")" | sed 's/ux_pick(/old_pick(/' >>"$tmp/balance.inc"
	echo '#define COMPARE' >>"$tmp/balance.inc"
fi
"${HOSTCC:-cc}" -std=gnu11 -O2 -Wall -Werror -I "$tmp" "$dir/trans-balance.c" -o "$tmp/test"
"$tmp/test"
