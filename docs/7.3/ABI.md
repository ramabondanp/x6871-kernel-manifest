<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Kontrak ABI X6871 7.3

[Audit paket M5](build/audit.md#verifikasi-lokal-m54) · [Kriteria satu build](build/README.md#uji-lokal-dengan-satu-build) · [Bukti per kandidat](STATUS.md)

| Pertanyaan | Dasar keputusan |
|---|---|
| Apakah modul bisa dimuat bersama kernel ini? | Periksa penyedia, CRC tiap simbol impor, generasi KMI, ukuran halaman dan dependensi pada paket yang sama. Kesamaan nama rilis saja tidak cukup. |
| Apakah ABI berubah? | Tinjau perubahan tipe dan ekspor melalui STG dan `stgdiff`. Gunakan pembanding dari konfigurasi yang sepadan. Catat jika pembanding tidak tersedia. |
| Apakah kandidat boleh diuji? | Penuhi delapan pemeriksaan lokal, audit statis dan [syarat firmware](firmware/165SP09/README.md#sebelum-memasang). Periksa setiap varian secara terpisah. |
| Apakah boleh dirilis? | Penuhi [syarat rilis publik](#syarat-rilis-publik) untuk tiap image. Pemindahan tooling mengikuti [syarat promosi](PLAN.md#menjadikan-73-profil-utama). |

## ABI lokal X6871

Gunakan ABI build `full` arm64 4 KiB `notrim` dari pin dan seri patch
yang sedang diuji. M5 membaca ekspor dan CRC langsung dari ELF
`vmlinux` hasil relink serta modul GKI produksi dan KUnit. M5 mencocokkan
nama, CRC dan penyedia dengan `Module.symvers`, lalu menyaring cakupan
menurut `abi_symbollist.raw` dan daftar izin X6871. Verifikasi paket
tetap memeriksa `vmlinux.symvers` dan setiap modul yang dikemas.

[Daftar izin lokal](../../experiment/7.3/abi/x6871/x6871.raw) berisi
simbol impor `vmlinux` di luar KMI, termasuk tiga tracepoint
`android_vh_freq_qos_*` untuk `cpudvfs.ko` sejak D5. Tambahan untuk
`trans_sched.ko` hanya `__tracepoint_android_vh_rust_binder_oneway`.
`drm_atomic_helper_unprepare_planes` untuk `mediatek_drm_v1.ko` dipakai
saat abort commit dan pelepasan prepared planes. Opsi Droidspaces
mengaktifkan `CONFIG_USER_NS` sehingga `make_kuid` dan `make_kgid`
menjadi ekspor `vmlinux` di luar KMI. Lima modul debug MTK dan
`mtk_hcp_isp71.ko` memanggil keduanya dengan `&init_user_ns`; simbol
data itu sudah diekspor sebelumnya dan kini juga masuk daftar lokal.
Task Turbo dan VIP Engine memakai `inherit_priority` dan `release_priority`
untuk status per transaksi. Kedua hook standar AOSP tidak dipakai modul
tersebut. Rust menginisialisasi status tanpa hook `transaction_init`.

Sejak AOSP `dd3a1291f49a`, `scheduler.ko` mengimpor `task_is_blocked`
dari vmlinux untuk VIP dan penyeimbangan beban. Kunci statis
`__sched_proxy_exec` tidak lagi diimpor langsung oleh modul mana pun.

Daftar konsumen tidak memuat CRC karena nilainya berubah setiap kernel
naik dan audit membacanya langsung dari ELF. Perbarui pemakai hanya bila
impor modul berubah. Tinjau perubahan bersama [daftar konsumen](../../experiment/7.3/abi/x6871/consumers.tsv)
dan [checksum](../../experiment/7.3/abi/x6871/SHA256SUMS) dalam commit
terpisah. Jangan membangkitkan daftar izin dari kandidat saat audit.

Audit statis dan [ABI lokal 8/8](build/audit.md#verifikasi-lokal-m54) wajib
sebelum uji perangkat. Untuk setiap perubahan dan kandidat final M6,
ikuti [uji lokal dengan satu build](build/README.md#uji-lokal-dengan-satu-build).
Kriteria berikut berlaku untuk paket dari build aktif.

1. Sumber dan pin cocok.
2. KMI dan `vermagic` konsisten.
3. Ekspor terproteksi dan tanda tangan modul GKI valid.
4. Dependensi boot awal dan recovery lengkap.
5. Penyedia dan CRC semua impor cocok dengan build.
6. Ekspor ELF cocok dengan symvers dan mencakup seluruh KMI build.
7. Seluruh impor `vmlinux` tercakup KMI build atau daftar izin lokal.
8. Daftar muat, Build ID dan DWARF `struct rq` konsisten untuk pemakai `runqueues`.

Audit lokal tidak membandingkan layout tipe lintas versi. Saat pin fork,
konfigurasi atau seri M4 berubah, jalankan [diagnostik STG manual](build/audit.md#diagnostik-stg)
dan catat selisih jika tersedia pembanding. Selisih ini dan pembanding Gerrit 4468023 PS6 bersifat diagnostik.

## Syarat rilis publik

Keputusan 26 Desember 2026. Setiap image yang dirilis harus memenuhi
semua syarat berikut.

1. Audit statis dan ABI lokal 8/8 lulus pada paket yang dirilis.
2. Selisih STG ditinjau setiap kali pin, patch atau konfigurasi kernel
   berubah.
3. Uji di perangkat lulus untuk boot, pengisian daya, Wi-Fi, Bluetooth,
   kamera, suspend dan pemakaian harian. Catat hasilnya di [STATUS](STATUS.md)
   bersama hash image yang diuji.

ABI resmi AOSP dicatat sebagai pembanding dan tidak menahan rilis. Syarat
lama meminta 8/8 terhadap `gki/aarch64/abi.stg`, tetapi build X6871 tidak
dapat memenuhinya.

- Modul X6871 memakai 1.079 simbol `vmlinux` di luar KMI build ini.
  Simbol itu tidak dijamin AOSP walau semua CRC cocok.
- Fork menambah hook dan opsi kernel yang tidak ada di AOSP. Merge stable
  juga mengubah CRC. Naik dari 7.3.6 ke 7.3.11 mengubah
  [2.806 dari 3.975 simbol](LTS-MERGE.md#tinjauan-stg-terhadap-736) yang diaudit.

Single Boot memuat kernel dan modul dari satu build, sehingga yang harus
cocok adalah keduanya. Ganti selalu bersamaan. Modul pihak ketiga yang
dibangun untuk GKI resmi bisa ditolak dan perlu dibangun ulang.

## Laporan ABI M3

Periksa modul terhadap kernel dan `Module.symvers` dari build yang sama.
Audit meliputi CRC, `vermagic`, KCFI, dependensi dan DWARF `struct rq`.
Laporan di `out_bazel_7.3/m2/` menyertakan selisih ekspor `stock` hanya
jika `Module.symvers` dan `include/config/kernel.release` di direktori
yang sama cocok dengan rilis AOSP pada `x-aosp-revision`.
Gunakan `STOCK_SYMVERS` untuk menunjuk `Module.symvers` dari build AOSP
terpisah. Keluaran `build-minimal.sh gki` pada fork tidak memenuhi syarat ini.
Laporkan ABI resmi **NOT RUN** selama acuan AOSP yang sesuai belum tersedia.
