#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Lab-private Clang cache. Never write into the Repo checkout.
set -euo pipefail
lab=$(realpath -e "$1")
mode=$2
cache="$lab/cache"
kleaf="$lab/build/kernel"
wrapper="$cache/cache-clang.sh"
pin=$(git -C build/kernel rev-parse HEAD)
[[ $lab =~ ^/[a-zA-Z0-9_./-]+$ && -d $cache && ! -L $cache && ! -L $lab/build ]] ||
    { echo "Cache compiler memerlukan lab terpisah dengan jalur sederhana" >&2; exit 1; }
binary=$(command -v ccache) || { echo "Instal ccache 4.x dahulu" >&2; exit 1; }
[[ $(ccache --version) == "ccache version 4."* ]] || exit 1
config() {
    printf 'cache_dir = %s/objects\nmax_size = 4G\ndirect_mode = false\n' "$cache"
}
if [[ $mode == init ]]; then
    mkdir "$lab/build" "$cache/objects"
    ln -s "$PWD/build/bazel_common_rules" "$PWD/build/bazel_mgk_rules" "$lab/build/"
    ln -s "$(realpath "$binary")" "$cache/ccache"
    install -m 700 "$(dirname "$0")/cache-clang.sh" "$wrapper"
    config > "$cache/ccache.conf"
    git clone --quiet --shared --no-checkout build/kernel "$kleaf"
    git -C "$kleaf" checkout --quiet --detach "$pin"
fi
[[ $mode == init || $mode == check ]]
[[ ! -L $kleaf && $(git -C "$kleaf" rev-parse HEAD) == "$pin" &&
   $cache/ccache -ef $binary && $lab/build/bazel_common_rules -ef build/bazel_common_rules &&
   $lab/build/bazel_mgk_rules -ef build/bazel_mgk_rules ]]
cmp "$wrapper" "$(dirname "$0")/cache-clang.sh"
cmp "$cache/ccache.conf" <(config)
# Restrict the override to the KernelBuild action. Do not modify modules_prepare,
# the compiler, Rust, host tools, signing or the kernel configuration.
rule=kleaf/impl/kernel_build.bzl
git -C "$kleaf" diff --quiet HEAD -- . ":!$rule"
[[ -z $(git -C "$kleaf" ls-files --others --exclude-standard) ]]
python3 - "$kleaf" "$rule" "$wrapper" "$mode" <<'PY'
from pathlib import Path
import subprocess
import sys
repo, rule, wrapper, mode = sys.argv[1:]
file = Path(repo, rule)
data = subprocess.check_output(["git", "show", "HEAD:" + rule], cwd=repo, text=True)
old = 'make -C ${{KERNEL_DIR}} ${{TOOL_ARGS}} O=${{OUT_DIR}} {make_goals}'
if data.count(old) != 1:
    raise SystemExit("Aturan KernelBuild berubah, tinjau cache compiler")
expected = data.replace(old, old.replace(' O=', ' CC=' + wrapper + ' O='))
if mode == "init":
    file.write_text(expected)
elif file.read_text() != expected:
    raise SystemExit("Aturan cache compiler berubah")
PY
