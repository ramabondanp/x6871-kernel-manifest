<!-- SPDX-License-Identifier: GPL-2.0-only -->

# NoMount pada Kernel 7.3

NoMount adalah subsistem VFS yang mengalihkan path dan menyuntikkan
berkas tanpa membuat mount. Pada profil 7.3 subsistem ini dibangun
langsung ke kernel (`CONFIG_NOMOUNT=y`) dari sumber
[maxsteeel/nomount](https://github.com/maxsteeel/nomount) commit
`cd1cc93` dengan protokol kernel 24. Aturan redirection disimpan di RAM;
`/proc/mounts` tidak berubah.

[Patch dan catatan port](#catatan-patch-impor)
memuat asal, perubahan untuk 7.3 dan syarat pelepasan. Hasil build,
audit dan batas uji ada di [status](../STATUS.md#nomount).

## Status singkat

Fork memuat `fs/nomount/` dan `CONFIG_NOMOUNT=y` sejak `60c3c99a099f`.
Tidak ada perubahan DTB/DTBO, daftar modul, UAPI atau ekspor KMI.
Lihat [bukti boot](../validation/history/builds.md#boot-pin-slub) dan [cakupan uji fungsi](../STATUS.md#nomount)
sebelum mencoba aturan pada perangkat.

## Mengapa built-in

Kernel 7.3 X6871 dibangun dari fork `common` X6871. NoMount
ditempatkan sebagai subsistem `fs/nomount` agar tidak memerlukan LKM
tambahan, tanda tangan modul atau daftar muat baru. Metamodule NoMount
mendeteksi driver yang sudah aktif melalui `nm version`, lalu tidak
memuat LKM bawaan. CLI `nm` dan metamodule tetap berasal dari rilis
NoMount pengguna (v2.4.0, protokol 24).

## Sumber dan port

- Patch: [`nomount.patch`](../../../profiles/7.3/patches/nomount/nomount.patch),
  kini commit fork `60c3c99a099f` ("fs: add NoMount as built-in VFS
  redirection subsystem") di atas `efadcaa75ba6`.
- Sumber hulu: commit `cd1cc931bafe07aafa42a5836fcaef0175a9d05a`,
  lima commit setelah v2.4.0; GPL-2.0-only.
- Perubahan port: SPDX pada berkas baru, impor namespace VFS Android
  dilewati untuk 7.x karena simbol 7.3 diekspor tanpa namespace, dan
  `-fno-stack-protector` hulu dihapus agar hardening GKI tetap aktif.
  Rincian ada di [catatan patch](#catatan-patch-impor).

## Build dan verifikasi

Gunakan [pin fork dan modul](../../../profiles/7.3/MODULES.md)
yang cocok. Jangan menerapkan ulang `nomount.patch`. Ikuti
[uji host NoMount](#uji-host-nomount) dan
[audit paket](../build/README.md#uji-lokal-dengan-satu-build). Untuk menjalankan
unit test NoMount dari root manifest, gunakan perintah berikut.

```bash
python3 -B -m unittest tests.build.test_nomount_73
```

## Memakai di perangkat

1. Pastikan [status kandidat](../STATUS.md) mengizinkan pengujian varian
   yang dipilih. Penuhi [syarat firmware 165SP09](../firmware/165SP09/README.md#sebelum-memasang)
   dan [syarat uji perangkat](../firmware/165SP09/MIGRATION.md#syarat-uji-perangkat).
   Siapkan boot stock untuk pemulihan. Gunakan hanya
   [salinan ekspor 7.3](../build/ci.md#ekspor-image-boot) dengan SHA-256 yang cocok.
   Pertahankan DTB dan DTBO stock.
2. Periksa `dmesg | grep -i nomount`. Pesan driver `NoMount: Loaded successfully`
   menandai inisialisasi. Pesan `nomount: boot completed safely.` saja
   belum membuktikan aturan VFS berfungsi.
3. Pasang metamodule NoMount v2.4.0 melalui KernelSU atau APatch.
   Jalankan `nm version` dari CLI NoMount dan pastikan protokol 24.
   Driver sudah built-in sehingga `nomount.ko` tidak diperlukan.
4. Uji penambahan dan pelepasan aturan, `whiteout`, `opaque` serta
   pengecualian UID. Bandingkan hasil akses berkas dan `/proc/mounts`
   sebelum dan sesudah setiap perubahan. Periksa log untuk `WARN` dan `BUG`.
5. Ulangi pada Android 16 DSU dan Android 17. Periksa suspend/resume
   dan pemulihan setelah reboot. Aturan CLI disimpan di RAM dan harus
   dipulihkan oleh metamodule setelah reboot.

## Batas dan risiko

- Dentri persisten 7.3 (`DCACHE_PERSISTENT`, antara lain procfs `self`)
  tidak dimodelkan oleh hijack dentry NoMount. Aturan pada pseudo-fs
  tersebut belum diuji dan bukan target modul X6871.
- Pemetaan `MAP_SHARED` yang dapat ditulis memakai berkas sumber, sehingga
  path sumber terlihat di `/proc/<pid>/maps`. Pemetaan baca dan privat
  tetap menampilkan path target.
- `nm clear` tidak langsung melepas mount sumber. Inode virtual yang
  pernah dibuka tetap berada di cache sampai cache dipangkas. Saat
  shutdown, NoMount memangkasnya sendiri setelah `sync()` dari PID 1.
- NoMount mengubah operasi VFS dan penyimpanan key; kegagalan dapat
  memengaruhi lookup berkas dan boot. Siapkan image `boot` stock untuk
  pemulihan.
- Hanya proses dengan `CAP_SYS_ADMIN` yang dapat mengirim aturan.
  Redirection dapat menyembunyikan berkas dari alat userspace; jangan
  menganggapnya sebagai batas keamanan.
- Sumber hulu menandai proyek ini untuk penelitian dan pengembangan.
  Tinjau integrasi di fork bila pin `common` atau API VFS berubah.

## Pelepasan

Lepas integrasi di fork bila NoMount mendukung 7.3 secara resmi dan
dapat dibangun sebagai LKM GKI tanpa patch `common`, atau bila
perubahan pin mengubah API VFS sehingga port ini tidak lagi sesuai.
Sebelum melepas, jalankan build penuh dari fork, audit lokal 8/8 dan
boot pada perangkat.

## Pemeriksaan VFS

### VFS-001

**Risiko lookup, reboot dan teardown NoMount** · Diterapkan (bukti host)

Uji di VM dengan KASAN, lockdep dan kCFI menemukan enam bug pada sumber
hulu. Semuanya terjadi pada kernel sebelum perbaikan dan tidak muncul
lagi sesudahnya. Hulu belum memiliki perbaikannya saat diperiksa pada
26 Desember 2026.

| Bug | Pemicu | Akibat sebelum perbaikan |
|---|---|---|
| Tulisan `mmap` hilang | Aplikasi menulis lewat `MAP_SHARED` ke berkas beraturan di ext4 atau f2fs | Seluruh 262144 byte uji terbaca nol. ext4 mencetak `WARNING`, f2fs tidak memberi peringatan |
| `umount` sumber gagal | Berkas beraturan pernah dibuka sebelum shutdown | `EBUSY` walau aturan sudah dilepas. `/data` dapat gagal dilepas saat reboot |
| Entri ganda | Aturan berkas menutupi berkas asli di filesystem baca-tulis atau berkas dengan hardlink | Nama yang sama tampil dua kali. Tepat 256 whiteout di satu direktori membuat semua nama tersembunyi muncul lagi |
| Node dilepas dua kali | Aturan dihapus lalu dipasang lagi saat proses lain membaca path itu | Akses memori di luar batas di `nm_reclaim` dan mount sumber tertahan |
| `readdir` memakai node yang sudah bebas | Aturan diganti saat direktori sedang dibaca | `slab-use-after-free` lalu Oops. Jendelanya sempit, jadi pembuktian memakai jeda buatan |
| Deadlock `O_CREAT` | Sumber berada di direktori yang sama dengan target dan baru diganti lewat rename | Proses macet dan direktori terkunci sampai reboot |

`d_splice_alias` pada direktori, rename dan penggantian sumber, whiteout,
opaque, aturan per UID dan pengecualian UID sesuai harapan di ext4, f2fs
dan target erofs dengan sumber f2fs.

[Boot di perangkat](../validation/history/builds.md#build-7311-dengan-perbaikan-nomount) dengan
perbaikan ini berhasil. Metamodule memuat aturan tujuh modul. Pada boot
itu, `fsck.f2fs` menemukan `/data` tidak dilepas bersih pada sesi sebelumnya:

```text
[   10.542709] fsck.f2fs:   from "7.3.6-android18-0-gae1841451edc-x6871-rama982-4k"
[   10.542775] fsck.f2fs: Info: checkpoint stop reason: shutdown(178)
[   10.631196] fsck.f2fs: Info: checkpoint state = 42 :  crc orphan_inodes sudden-power-off
```

Sesi itu berakhir sebelum image dengan perbaikan ini dijalankan. Gejalanya
sejalan dengan bug `umount`, tetapi penyebabnya belum dibuktikan. Reboot
biasa dari image ini lalu periksa baris yang sama. `sudden-power-off`
seharusnya tidak muncul lagi bila `/data` terlepas bersih.

**`/data` masih gagal dilepas saat reboot** dari paket 28 Desember 2026
pukul 09.05 WIB, yang sudah memuat perbaikan ini:

```text
[ 2932.983151][    T1] init: umount timeout, last resort, kill all and try
[ 2933.158491][    T1] init: Umount /data failed, try to use ioctl to shutdown
[ 2933.158557][    T1] init: Invoking F2FS_IOC_SHUTDOWN during shutdown
```

Percobaan `umount` berakhir dengan `Device or resource busy`. Boot
berikutnya kembali mencatat `sudden-power-off`, tanpa galat sistem berkas.
Kernel 7.4 menunjukkan kegagalan `umount` yang sama. Penahannya belum
diketahui dan kaitannya dengan NoMount belum terbukti. Ulangi reboot
dengan modul NoMount dinonaktifkan untuk membedakannya.

**Belum diuji di perangkat:** reboot tanpa modul NoMount, isi tiap aturan,
suspend/resume dan pemulihan aturan setelah reboot paksa. VM memakai
x86_64, sehingga hasilnya tidak menggantikan uji perangkat. Ikuti [uji perangkat](#memakai-di-perangkat)
dan batasi aturan awal pada berkas yang dapat dipulihkan.

## Uji host NoMount

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Gunakan lab `full` dari [pin fork aktif](../STATUS.md#fork-common).
[Siapkan sumber](../validation/README.md#menyiapkan-sumber-untuk-simulasi) bila lab belum diselaraskan.
Skrip memeriksa `fs/nomount/`, hook Kconfig/Makefile/defconfig,
prototipe VFS 7.3 dan hasil deteksi Makefile.

```bash
python3 -B "$profil/tests/vfs/check-nomount.py" "$lab"
```

Uji perilaku menjalankan `common` dari lab di VM x86_64. Skrip membangun
kernel kecil, lalu memeriksa aturan, `mmap`, stres paralel dan urutan
shutdown pada ext4, f2fs dan target erofs. Diperlukan `qemu-system-x86`,
`busybox-static`, `e2fsprogs`, `f2fs-tools`, `erofs-utils` dan `gcc`.
Jalankan lagi setiap kali `fs/nomount` atau pin `common` berubah.

```bash
bash "$profil/tests/vfs/check-nomount-vm.sh" "$lab"
```

Log tersimpan di `$TMPDIR/nomount-vm/`. Lockdep mencetak
`possible recursive locking detected` karena direktori virtual dan
sumbernya sekelas. Skrip hanya menganggapnya gagal bila kedua alamat
kuncinya sama.

Lanjutkan ke [uji fungsi](#memakai-di-perangkat) setelah verifikasi paket.

## Catatan patch impor

[Patch NoMount](../../../profiles/7.3/patches/nomount/nomount.patch) menambahkan subsistem VFS NoMount di
`fs/nomount/`, sumber `fs/Kconfig`, entri `fs/Makefile`, dan
`CONFIG_NOMOUNT=y` pada `arch/arm64/configs/gki_defconfig`. Patch ini
kini terintegrasi sebagai commit fork `60c3c99a099f` ("fs: add NoMount
as built-in VFS redirection subsystem") di atas `efadcaa75ba6`; berkas
patch dipertahankan sebagai acuan impor. Isinya tidak bergantung pada
patch scheduler, Binder, firmware atau swap.

### Sumber

| Keterangan | Nilai |
|---|---|
| Repositori | [maxsteeel/nomount](https://github.com/maxsteeel/nomount), cabang `master` |
| Revisi | `cd1cc931bafe07aafa42a5836fcaef0175a9d05a` (lima commit setelah v2.4.0) |
| Berkas hulu | `kernel/src/nomount.c`, `nomount.h`, `Kconfig`, `Makefile` |
| Protokol kernel | `NOMOUNT_BASE_VERSION "24"` |
| Lisensi | GPL-2.0-only; SPDX ditambahkan pada keempat berkas baru |
| Pin common impor | `01edf3f5566fbf2637ea7d5b2cf0252f756fa0cf` (basis AOSP) |
| Commit fork | `60c3c99a099fa1732183c9cf5e9b2038e77fd250` di atas `efadcaa75ba6` |

### Port ke 7.3

- Impor namespace `ANDROID_GKI_VFS_internal_*`, `VFS_internal_*` dan
  `ANDROID_GKI_VFS_EXPORT_ONLY` hanya diperlukan sampai 6.18. Pada 7.3
  simbol VFS internal yang dipakai NoMount diekspor dengan
  `EXPORT_SYMBOL` tanpa namespace, sehingga blok impor dilewati untuk
  versi 7.x.
- `nm_inode_is_new()` memakai `inode_state_read_once()` untuk 6.19 ke
  atas; jalur ini sudah ada di sumber hulu.
- API 7.3 lain yang dipakai sudah cocok: `getattr` empat argumen dengan
  idmap, `d_revalidate` empat argumen, `iterate_shared` tanpa
  `->iterate`, `mmap_prepare`, `xattr_handler.get` tanpa `__get`, dan
  `fscrypt_get_inode_info()`. Makefile mendeteksi fitur dari header.
- Hardening GKI dipertahankan: `-fno-stack-protector` dari Makefile
  hulu dihapus agar stack protector tetap aktif untuk `fs/nomount`.
  Flag lain mengikuti hulu (`-O3`, `-std=gnu11`,
  `-Wno-declaration-after-statement`).
- `config NOMOUNT` memakai `default n` dan diaktifkan eksplisit melalui
  `CONFIG_NOMOUNT=y`. Hulu memakai `default y`; dengan `default y`,
  `savedefconfig` Kleaf menghapus baris defconfig dan pemeriksaan
  konfigurasi GKI gagal. `default n` juga menjaga fitur tetap opt-in
  pada konfigurasi lain.
- `NOMOUNT_COMMITS` tidak aktif karena repo `common` bukan repo
  NoMount; versi yang dilaporkan tetap `24`.

### Integrasi build

- `fs/nomount/Kconfig` memilih `KEYS`, yang sudah aktif pada konfigurasi
  GKI 7.3.
- `CONFIG_NOMOUNT=y` membuat subsistem built-in di `Image`; tidak ada
  modul baru, perubahan daftar muat, header UAPI, DTB/DTBO atau ekspor
  KMI.
- `nomount_init` mendaftarkan key type `nomount` melalui `fs_initcall`.
  `MODULE_IMPORT_NS` untuk 7.x tidak ikut dikompilasi.

### Verifikasi

Perintah dan cakupan uji host ada di [Uji host NoMount](#uji-host-nomount).
Uji host juga memeriksa SPDX dan ketiadaan `BUG()` atau `WARN()`.
Hasil build, audit ABI lokal serta batas uji dicatat di
[status](../STATUS.md#nomount).
