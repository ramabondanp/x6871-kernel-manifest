#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Bangun kernel, modul dan dua image Single Boot, lalu audit ABI lokal. Jalankan dari ws.
set -euo pipefail
umask 077
usage() {
    cat <<'EOF'
Pemakaian: build.sh [opsi] [tahap] [OUT]
Tanpa tahap, semuanya dijalankan berurutan. OUT bawaan ../out-7.3.
  source    siapkan salinan sumber sesuai pin
  kernel    bangun kernel dan modul GKI
  modules   bangun modul device dan vendor
  image     kemas image standar dan KernelSU
  audit     periksa ABI lokal, KCFI dan struktur privat
Opsi: --development --ccache --low-resource --clean --pin common|device|vendor=SHA
EOF
}
misuse() { usage >&2; exit 2; }
start=$SECONDS
# Pin uji dibangun dari salinan manifest agar repo tetap bersih.
for arg in "$@"; do
    [[ $arg != --pin ]] || exec "$(dirname "$0")/tools/build/trial-pins.sh" "$@"
done
clean=0
while [[ ${1:-} == -* ]]; do
    case "$1" in
        --low-resource) export BUILD_MODE=low-resource ;;
        --clean) clean=1 ;;
        --ccache) export USE_CCACHE=1 ;;
        --development) export ZSTD_LEVEL=${ZSTD_LEVEL:-10} ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Opsi tidak dikenal: $1" >&2; misuse ;;
    esac
    shift
done
stage=all
case "${1:-}" in
    source|kernel|modules|image|audit) stage=$1; shift ;;
esac
[[ $# -le 1 ]] || misuse
source "$(dirname "$0")/tools/common.sh"
if [[ ${USE_CCACHE:-0} == 1 ]]; then
    command -v ccache >/dev/null && [[ $(ccache --version) == "ccache version 4."* ]] ||
        die "--ccache memerlukan ccache 4.x"
fi
target=${1-../out-7.3}
[[ -n $target && ! -L $target ]] || die "Lokasi output tidak valid"
out=$(realpath -m -- "$target")
[[ $out != / && $out != "$WS" && $out != "$WS/"* && $WS != "$out/"* &&
   $out != "$ROOT" && $out != "$ROOT/"* && $ROOT != "$out/"* ]] ||
    die "Pisahkan output dari workspace dan manifest"
[[ -d $out ]] || mkdir -- "$out"
# Kunci fd 5 dipegang selama pembersihan, build dan audit.
exec 5<"$out"
flock -n 5 || die "Output sedang digunakan"
lab=$out/lab
work=$out/work
# Tolak tahap yang belum siap sebelum hasil lama dibersihkan.
if [[ $stage != all && $stage != source ]]; then
    (( clean == 0 )) || die "--clean hanya untuk build lengkap atau tahap source"
    [[ $(cat "$lab/.config-key" 2>/dev/null) == "$(config_key)" ]] ||
        die "Lab belum ada atau toolchain berubah, jalankan build.sh tanpa tahap dahulu"
    verify_lab "$lab"
fi
case $stage in
    modules) require_kernel "$lab" ;;
    image) require_modules "$lab" ;;
    audit) require_image "$lab" "$work" ;;
esac
python3 -B "$PROFILE/tools/build/output.py" "$out" "$(config_key)" "$(kernel_key)" "$clean" "$stage"
echo "[out] $out" >&2
echo "[resource] CPU=$BUILD_CPUS RAM=${BUILD_RAM_MIB}MiB Kbuild=$JOBS Zstd=$ZSTD_LEVEL" >&2
exec 6>>"$lab.pipeline.lock"
flock -n 6 || die "Lab sedang digunakan"

run() {
    [[ $stage != all && $stage != "$1" ]] || timed_step "$@"
}
run source "$PROFILE/tools/build/source.sh" "$lab"
run kernel "$PROFILE/tools/build/kernel.sh" "$lab"
run modules "$PROFILE/tools/build/modules.sh" "$lab"
run image "$PROFILE/tools/image/image.sh" "$lab" "$work"
run audit "$PROFILE/tools/verify/audit.sh" "$lab" "$work" "$out/audit"
[[ ${USE_CCACHE:-0} != 1 ]] || ccache --show-stats >&2
[[ $stage != all ]] || (cd "$work/dist" && sha256sum -c SHA256SUMS)
echo "[time] total $((SECONDS - start))s" >&2
