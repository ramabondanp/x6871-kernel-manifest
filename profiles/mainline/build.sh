#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bangun profil mainline dengan alat 7.3. Jalankan dari ws profil ini.
set -euo pipefail
X6871_PROFILE=$(cd -- "$(dirname -- "$0")" && pwd -P)
export X6871_PROFILE
exec "$X6871_PROFILE/../7.3/build.sh" "$@"
