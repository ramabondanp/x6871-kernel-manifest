#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bootstrap a fresh, pinned workspace. Never replace an existing checkout.
set -euo pipefail
umask 077
profile=$(cd "$(dirname "$0")" && pwd -P)
sparse=1
snapshot=
while (( $# )); do
    case $1 in
        --full-clang) sparse=0; shift ;;
        --snapshot) snapshot=$(realpath -e "${2:?Direktori snapshot belum diisi}"); shift 2 ;;
        -*) echo "Opsi tidak dikenal: $1" >&2; exit 2 ;;
        *) break ;;
    esac
done
[[ $# == 1 ]] || { echo "sync.sh [--full-clang] [--snapshot DIR] DIREKTORI_BARU" >&2; exit 2; }
read -r JOBS _ < <(python3 "$profile/tools/build/resources.py")
export JOBS
mkdir -- "$1"
cd -- "$1"
export REPO_CONFIG_DIR="$PWD/config" TMPDIR="$PWD/tmp"
mkdir config tmp ws
cd ws
base=$(python3 -c 'import runpy, sys; print(runpy.run_path(sys.argv[1])["BASE"])' \
    "$profile/tools/build/verify-manifest.py")
repo init -u https://android.googlesource.com/kernel/manifest -b "$base" --depth=1 --no-clone-bundle
mkdir -p .repo/local_manifests
cp "$profile/local_manifest-7.3.xml" .repo/local_manifests/x6871-7.3.xml
if (( sparse )); then
    cp "$profile/sparse-clang.xml" .repo/local_manifests/x6871-sparse-clang.xml
fi
repo manifest -o ../resolved.xml
if (( sparse )); then
    grep -q 'sparse-path' ../resolved.xml || { echo "Repo belum mendukung sparse-path" >&2; exit 1; }
fi
if [[ -n $snapshot ]]; then
    python3 "$profile/tools/build/snapshot.py" fetch "$snapshot"
else
    repo sync -n -c -j"$JOBS" --no-clone-bundle --no-tags --fail-fast
fi
repo sync -l -j"$JOBS" --fail-fast
python3 "$profile/tools/build/verify-manifest.py" --ws "$PWD"
repo manifest -r -o ../locked.xml
"$profile/setup.sh"
