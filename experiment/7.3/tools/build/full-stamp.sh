#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Keep Kleaf's revision and all other projects' SCM status intact.
set -eo pipefail
# Only the verified lab overlay may have staged Single Boot changes.
suffix=""
if [[ -f single_boot/loader.config ]]; then suffix="(-dirty)?"; fi
build/kernel/kleaf/workspace_status.sh |
    sed -E '/^STABLE_SCMVERSIONS /s/("common": *"-g[0-9a-f]+)'"$suffix"'"/\1-x6871-rama982"/'
