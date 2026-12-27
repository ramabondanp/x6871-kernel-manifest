#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Both Kbuild trees provide source -> srcroot. Match paths across independent
# output directories only for plain in-tree C objects. Keep the original
# Kbuild prefix mapping for __FILE__ and always preprocess generated headers.
set -eu
if [[ -z ${srcroot:-} || ! -L source || ! source -ef $srcroot || -n ${KBUILD_EXTMOD:-} ||
      " $* " != *" -c "* || " $* " != *" -fmacro-prefix-map=$srcroot/= "* ]]; then
    exec clang "$@"
fi
args=()
compile=0
for arg in "$@"; do
    case "$arg" in
        "$srcroot/"*.c) compile=1; arg=source/${arg#"$srcroot/"} ;;
        "$srcroot/"*|-I"$srcroot/"*|-fmacro-prefix-map="$srcroot/"=)
            arg=${arg/"$srcroot/"/source/} ;;
    esac
    args+=("$arg")
done
(( compile )) || exec clang "$@"
dir=${0%/*}
# Keep host overrides (including remote storage and sloppiness) out of this lab.
for key in "${!CCACHE_@}"; do unset "$key"; done
export CCACHE_CONFIGPATH="$dir/ccache.conf"
# ccache hashes the working directory for -g objects. The fixed compilation
# directory below keeps it out of the output, so M4 can reuse M3 objects.
export CCACHE_NOHASHDIR=1
exec "$dir/ccache" clang "${args[@]}" -fdebug-compilation-dir=/proc/self/cwd
