#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Exercise the actual cluster allocator from a prepared lab without booting it.
set -euo pipefail
source "$(dirname "$0")/../../profile.env"
[[ $# == 1 ]] || die "Pemakaian: check-swap.sh LAB_FULL"
lab=$(realpath "$1")
series="$PROFILE/patches/common-7.3"
(cd "$series" && sha256sum -c --quiet "$lab/SHA256SUMS")
tmp=$(mktemp -d "$TMPDIR/swap-test.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/mm"
cp "$lab/common/mm/swapfile.c" "$tmp/mm/"
cd "$tmp"
for reserve in 1 0; do
    if (( !reserve )); then
        git apply -R "$series/mm/swap-reclaim-reserve.patch"
    fi
    sed -n '/^#define SWAP_TABLE_RESERVE/p
            /^static struct mempool \*swap_.*pool /p
            /^static void __init swap_table_reserve_init(/,/^}/p
            /^static void swap_cluster_free_table_folio_rcu_cb(/,/^}/p
            /^static void swap_cluster_free_count_table(/,/^}/p
            /^static void swap_memcg_table_free(/,/^}/p
            /^static void swap_cluster_free_table(/,/^}/p
            /^static int swap_cluster_alloc_table(/,/^}/p
            /^swap_cluster_populate(/i static struct swap_cluster_info *
            /^swap_cluster_populate(/,/^}/p' mm/swapfile.c > swap-functions.h
    "${HOSTCC:-cc}" -std=gnu11 -Wall -Wextra -Werror -DEXPECT_RESERVE="$reserve" \
        -I. "$PROFILE/tools/checks/swap-reclaim.c" -o check-swap
    ./check-swap
done
