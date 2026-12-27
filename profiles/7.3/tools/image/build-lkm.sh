#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Build only the external module. Leave the kernel's host tools untouched.
set -euo pipefail
source "$(dirname "$0")/../common.sh"
lab=$1
work=$2
tmp=$3
pin=$4
jobs=$5
src="$lab/common"
out="$work/out"
repo="$work/kernelsu.git"
if [[ ! -d $repo ]]; then
    git clone --bare --single-branch --branch v3.3.2-7.3 \
        https://github.com/ramabondanp/kernelsu.git "$tmp/cache.git"
    mv -T "$tmp/cache.git" "$repo"
fi
if ! git --git-dir="$repo" cat-file -e "$pin^{commit}" 2>/dev/null; then
    git --git-dir="$repo" fetch --no-tags origin "$pin"
fi
# Kbuild derives the version from git history. Never build a shallow snapshot.
git clone --quiet --local --no-checkout "$repo" "$tmp/source"
git -C "$tmp/source" checkout --quiet --detach "$pin"
[[ $(git -C "$tmp/source" rev-parse HEAD) == "$pin" ]]
[[ $(git -C "$tmp/source" rev-parse --is-shallow-repository) == false ]]
git -C "$tmp/source" apply "$PROFILE"/patches/kernelsu/*.patch
kernel="$tmp/source/kernel"
cc -O2 "$kernel/tools/check_symbol.c" -o "$tmp/check_symbol"

# Use the fork's pinned DDK host recipe only on a private copy. Its module
# uses private symbols, so validate every import against the linked vmlinux.
scripts="$src/scripts/mod"
MODPOST="$tmp/modpost.c"
cp "$scripts/modpost.c" "$MODPOST"
grep -E 'sed -i .*check_exports|sed -i .*s->module = exp->module' \
    "$tmp/source/.github/workflows/ddk-lkm.yml" > "$tmp/ddk.sh"
echo "dab649af4687b991d8c78004e9d848da93ab35796128e99fba5e39d6f629bb58  $tmp/ddk.sh" | sha256sum -c -
source "$tmp/ddk.sh"
cc -O2 -I"$scripts" -I"$out/scripts/mod" -I"$src/scripts/include" \
    "$MODPOST" "$scripts"/{file2alias,sumversion,symsearch}.c -o "$tmp/modpost"

# The recipe records no symbol versions. Upstream modpost writes the empty name
# table as invalid C, while the AOSP version writes assembly.
versions=()
if grep -q 'char ____version_ext_names\[\]\\n' "$MODPOST"; then
    versions=(CONFIG_EXTENDED_MODVERSIONS=)
fi

cd "$src"
# The build ID covers debug paths, so hide the random build folder.
KCFLAGS="$KCFLAGS -ffile-prefix-map=$tmp/=" KAFLAGS="-ffile-prefix-map=$tmp/=" make -C "$src" O="$out" "${TOOL_ARGS[@]}" M="$kernel" MO="$tmp/mod" \
    MODPOST="$tmp/modpost" CONFIG_KSU=m "${versions[@]}" -j"$jobs" modules
llvm-strip --strip-debug -o "$tmp/kernelsu.ko" "$tmp/mod/kernelsu.ko"
"$tmp/check_symbol" "$tmp/kernelsu.ko" "$out/vmlinux"
# Re-encode from this module's DWARF, independently of the kernel's split BTF.
pahole --btf_encode_detached="$tmp/module.btf" "$tmp/mod/kernelsu.ko"
llvm-objcopy --dump-section ".BTF=$tmp/kernel.btf" "$out/vmlinux" /dev/null
