#!/bin/busybox sh
# SPDX-License-Identifier: GPL-2.0-only
# PID 1 di VM check-nomount-vm.sh. Kernel memberi src= dan target= lewat env.
export PATH=/bin
/bin/busybox --install -s /bin
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
echo 5 >/proc/sys/kernel/printk

total=0
gagal=0
cek() {
	total=$((total + 1))
	if [ "$2" = "$3" ]; then
		echo "lulus: $1"
	else
		gagal=$((gagal + 1))
		echo "GAGAL: $1: dapat [$2] harap [$3]"
	fi
}
daftar() { nm-uji list "$1" | sort | tr '\n' ' '; }
isi() { cat "$@" 2>/dev/null | tr '\n' ' '; }
buang_cache() { sync; echo 3 >/proc/sys/vm/drop_caches; }
terpasang() { grep -c " $1 " /proc/mounts; }

case "$src" in ext4) dev=/dev/vda ;; *) dev=/dev/vdb ;; esac
m=/m/$src
mkdir -p "$m"
mount -t "$src" "$dev" "$m" || echo "GAGAL: mount $src"
R=$m/mod
mkdir -p "$R/rdir/deep"
echo mod >"$R/a"
echo r1 >"$R/rdir/r1"
echo dalam >"$R/rdir/deep/z"
ln -s r1 "$R/rdir/link"
if [ "$target" = erofs ]; then
	mkdir -p /m/erofs
	mount -t erofs -o ro /dev/vdc /m/erofs || echo "GAGAL: mount erofs"
	S=/m/erofs/sys
else
	S=$m/sys
	cp -a /pohon/sys "$S"
	rm "$S/hl/h2"
	ln "$S/hl/h1" "$S/hl/h2"
fi
chmod -R a+rX "$m"
jumlah_mount=$(wc -l </proc/mounts)
echo "=== sumber $src, target $target, protokol $(nm-uji version)"

# Berkas: alih, suntik, jalur virtual, daftar tanpa entri ganda.
nm-uji add "$S/dir/f1" "$R/a" 0
cek "berkas dialihkan" "$(isi "$S/dir/f1")" "mod "
cek "entri asli tidak ganda" "$(daftar "$S/dir")" "f1 f2 sub "
nm-uji add "$S/dir/baru" "$R/a" 0
cek "berkas disuntik" "$(isi "$S/dir/baru") $(daftar "$S/dir")" "mod  baru f1 f2 sub "
nm-uji add "$S/hl/h1" "$R/a" 0
cek "hardlink tidak ganda" "$(daftar "$S/hl")" "h1 h2 "
nm-uji add "$S/x/y/z" "$R/a" 0
cek "jalur virtual" "$(find "$S/x" | sort | sed "s#$S/##" | tr '\n' ' ')" "x x/y x/y/z "

# Whiteout, termasuk lebih dari 255 dalam satu direktori.
nm-uji add "$S/dir/f2" - 4
cek "whiteout" "$(isi "$S/dir/f2") $(daftar "$S/dir")" " baru f1 sub "
nm-uji whiteouts "$S/w" 256
cek "256 whiteout" "$(daftar "$S/w")" ""

# Direktori lewat d_splice_alias, opaque, dan perubahan pada sumber.
nm-uji add "$S/vdir" "$R/rdir" 0
cek "direktori dan symlink" "$(isi "$S/vdir/r1" "$S/vdir/deep/z" "$S/vdir/link")" "r1 dalam r1 "
nm-uji add "$S/dir/sub" "$R/rdir" 8
nm-uji add "$S/dir/sub/r1" "$R/rdir/r1" 0
cek "opaque" "$(daftar "$S/dir/sub")" "r1 "
buang_cache
cek "setelah cache dibuang" "$(isi "$S/vdir/deep/z" "$S/dir/sub/r1")" "dalam r1 "
cd "$S/vdir/deep" || echo "GAGAL: cd"
mv "$R/rdir/deep" "$R/rdir/pindah"
cek "rename direktori sumber" "$(isi "$S/vdir/pindah/z" "$S/vdir/deep/z")" "dalam "
cd /
mkdir "$R/rdir/deep"
echo ganti >"$R/rdir/deep/z"
cek "direktori sumber diganti" "$(isi "$S/vdir/deep/z")" "ganti "
echo baru >"$R/a.n"
mv "$R/a.n" "$R/a"
cek "berkas sumber diganti" "$(isi "$S/dir/f1")" "baru "
echo mod >"$R/a"

# UID: aturan khusus UID dan pengecualian UID.
nm-uji add "$S/dir/u" "$R/a" 0 1234
cek "UID cocok" "$(nm-uji as 1234 cat "$S/dir/u" 2>/dev/null)" mod
cek "UID lain" "$(nm-uji as 77 cat "$S/dir/u" 2>/dev/null)" ""
nm-uji adduid 77
cek "UID dikecualikan" "$(nm-uji as 77 cat "$S/dir/f1") $(isi "$S/dir/f1") $(nm-uji as 77 cat "$S/dir/f1")" "asli mod  asli"
nm-uji deluid 77
cek "pengecualian dicabut" "$(nm-uji as 77 cat "$S/dir/f1")" mod

# Tulisan lewat mmap MAP_SHARED harus sampai ke berkas sumber.
if [ "$target" != erofs ]; then
	: >"$R/sp"
	nm-uji add "$S/dir/sp" "$R/sp" 0
	nm-uji mmap-write "$S/dir/sp" 262144
	buang_cache
	nm-uji mmap-verify "$R/sp" 262144
	cek "mmap tulis lewat aturan" $? 0
	echo tulis >"$S/dir/f1"
	cek "write lewat aturan" "$(isi "$R/a")" "tulis "
fi
cek "/proc/mounts tetap" "$(wc -l </proc/mounts)" "$jumlah_mount"

# Penghapusan, lalu O_CREAT saat sumber sedirektori baru diganti.
nm-uji del "$S/dir/f1"
nm-uji del "$S/dir/f2"
nm-uji del "$S/dir/sub/r1"
nm-uji del "$S/dir/sub"
cek "aturan dihapus" "$(isi "$S/dir/f1" "$S/dir/f2" "$S/dir/sub/s")" "asli lain sub "
nm-uji clear
if [ "$target" != erofs ]; then
	mkdir "$m/satu"
	echo a >"$m/satu/f"
	echo b >"$m/satu/src"
	nm-uji add "$m/satu/f" "$m/satu/src" 0
	isi "$m/satu/f" >/dev/null
	echo c >"$m/satu/src.n"
	mv "$m/satu/src.n" "$m/satu/src"
	buang_cache
	(echo d >>"$m/satu/f"; echo ya >/selesai) &
	sleep 3
	cek "O_CREAT pada sumber sedirektori" "$(isi /selesai)" "ya "
	nm-uji clear
fi

echo "=== stres"
nm-uji stress "$S" "$R" "${detik:-40}"
cek "stres" $? 0
nm-uji clear
sleep 1
buang_cache
cek "semua aturan lepas" "$(isi "$S/dir/f1") $(ls "$S" | tr '\n' ' ')" "asli  dir hl w "
[ "$target" = erofs ] && umount /m/erofs
umount "$m"
cek "umount setelah dilepas" "$(terpasang "$m")" 0
mount -t "$src" "$dev" "$m"
[ "$target" = erofs ] && mount -t erofs -o ro /dev/vdc /m/erofs

# Shutdown: hanya sync() PID 1 yang melepas aturan dan mount sumber.
nm-uji add "$S/dir/f1" "$R/a" 0
nm-uji add "$S/dir/baru" "$R/a" 0
nm-uji add "$S/vdir" "$R/rdir" 0
isi "$S/dir/f1" "$S/vdir/r1" >/dev/null
sync
cek "sync biasa tidak melepas" "$(isi "$S/dir/baru")" "$(isi "$R/a")"
umount "$m" 2>/dev/null
cek "umount ditahan aturan" "$(terpasang "$m")" 1
echo "=== $total uji, $gagal gagal"
exec nm-uji shutdown "$m" "$S/dir/baru" "$S/dir/f2" "$R/a"
