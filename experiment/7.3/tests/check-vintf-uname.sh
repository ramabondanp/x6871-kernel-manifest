#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Exercise the actual M4 uname helper with synthetic task identities.
set -euo pipefail
work=${1:?Berikan direktori work M4}
tmp=$(mktemp -d "${TMPDIR:-$HOME/tmp}/vintf-XXXXXX")
trap 'rm -rf "$tmp"' EXIT
src="$work/common/kernel/sys.c"
grep -Fqx '__setup("single_boot.vintf_uname_compat=", vintf_uname_compat_setup);' "$src"
grep -Fq 'compat_vintf_release(tmp.release);' "$src"
{
    sed -n '/^static bool vintf_uname_compat /p' "$src"
    sed -n '/^static void compat_vintf_release(/,/^}/p' "$src"
} > "$tmp/compat.inc"
"${CC:-cc}" -std=c11 -Wall -Wextra -Werror -I"$tmp" \
    "$(dirname "$0")/vintf-uname.c" -o "$tmp/check"
"$tmp/check" "$(cat "$work/out/include/config/kernel.release")"
