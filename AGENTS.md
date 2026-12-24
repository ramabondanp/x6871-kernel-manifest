<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Aturan Kerja X6871

Berkas ini memuat aturan umum lintas versi kernel. Perbarui di sini bila
aturan kerja bersama berubah. Simpan pilihan profil, pin, perintah, tahapan
dan hasil uji di konfigurasi serta [dokumentasi profil](docs/README.md).

## Pilihan profil untuk agen

**Gunakan Linux 7.3 profil `full` untuk setup, sinkronisasi, pengembangan
dan build jika pengguna tidak menyebut versi.** Berlaku juga untuk
onboarding cloud. Status rilis 7.3 masih eksperimental.

- Mulai dari [setup 7.3](docs/7.3/build/ci.md#server-sementara).
  Untuk workspace baru, jalankan `./experiment/7.3/sync.sh ../x6871-7.3`
  dari akar manifest. Skrip ini sudah menjalankan setup.
- Untuk workspace yang sudah ada, periksa pin dan perubahan lokal dulu.
  Jalankan [build 7.3](docs/7.3/build/README.md) dari direktori `ws`
  dengan `"$MANIFEST_ROOT/experiment/7.3/build-kernelsu.sh"`.
- `6.18-lts` adalah profil stabil lama yang tidak aktif dikembangkan.
  Gunakan hanya jika diminta atau untuk uji regresi alat bersama.
  `setup.sh` dan `build.sh` di akar repo khusus 6.18. Jangan menjalankannya
  untuk 7.3 atau mengganti profil saat setup 7.3 gagal.

## Prinsip keputusan

- Utamakan perubahan yang memberi fungsi nyata atau memperbaiki akar masalah.
  Jangan membuat stub, modul palsu atau ioctl palsu untuk menyembunyikan log.
  Lewati stub yang tidak berfungsi.
- Jika cara yang dicoba gagal, cari cara lain yang benar atau catat
  keterbatasannya. Buka kembali item yang dilewati hanya bila ada sumber
  resmi atau regresi terukur.
- Baca dokumen dan konteks terkait secara utuh sebelum bertindak. Catat
  commit ID awal lintas repo. Pastikan temuan nyata dan jalurnya aktif di
  X6871 sebelum membuat patch. Hentikan jika temuan keliru.
- Tulis dan verifikasi perbaikan di sesi yang sama bila memungkinkan.
  Lepas percobaan yang gagal agar solusi sementara tidak menumpuk.
- Prioritaskan fakta terverifikasi dan dampak nyata. Jangan mendahulukan
  spekulasi, kode mati atau jalur yang hanya dapat diakses dengan hak istimewa.
- Minimalkan token berpikir. Bernalar seperlunya saja.
  Tetapkan pendekatan dengan cepat, dan begitu sebuah ide terbukti benar,
  lanjut ke langkah berikutnya. Utamakan tindakan dan verifikasi, dan jaga
  pembahasan tetap praktis dan langsung ke inti. Jaga agar proses berpikir
  dan jawaban akhir tetap ringkas.

## 1. Lingkup dan rilis

- Ikuti profil yang diminta atau pilihan bawaan di atas. Periksa status, rencana dan panduan profil sebelum
  memilih perintah build. Pertahankan jalur utama dan cadangan tiap profil.
- Jaga perilaku skrip root dan verifikasi profil stabil saat mengerjakan
  eksperimen. **Uji regresi kedua profil, stabil dan eksperimen, setiap
  kali mengubah alat bersama.**
- Profil yang dibekukan menjadi arsip. Jangan lakukan commit, backport
  atau build rutin pada profil tersebut.
- Tulis README untuk pengguna. Simpan rincian teknis dan status di
  `docs/<versi>/`.

## 2. Sumber kebenaran

- Gunakan DTB, DTBO dan modul `.ko` dari dump firmware stock untuk
  menentukan perilaku bawaan X6871.
- Sumber modul di tree adalah hasil port. Gunakan donor hanya sebagai
  referensi porting. Jangan menyimpulkan isi stock dari kedua sumber itu.
- Acuan stock dan target firmware 7.3 adalah [165SP09](docs/7.3/firmware/165SP09/README.md).
  [Firmware 155](docs/7.3/firmware/165SP09/README.md#uji-boot-pada-firmware-155)
  hanya untuk uji boot. Jangan menambah jalur kompatibilitas driver untuknya.

## 3. Donor dan sumber eksternal

Lihat [unduhan referensi](docs/hardware/REFERENCES.md).
Jangan commit berkas donor, tarball atau dump firmware ke repo.

## 4. Commit, checkpatch, dan push

- Satu commit untuk satu topik. Jangan menggabungkan beberapa perbaikan.
  Pisahkan pemindahan kode dari perubahan perilaku agar setiap commit
  dapat dibangun. Hindari commit yang hanya memformat ulang kode vendor lama.
- Sertakan header `SPDX-License-Identifier` yang kompatibel dengan
  `GPL-2.0-only` pada berkas baru. Letakkan di baris pertama berkas C
  dan header (gunakan `/* */` pada header) atau setelah shebang skrip.
  `MODULE_LICENSE()` tidak menggantikan SPDX.
- Buat commit baru untuk perbaikan, analisis, hasil build dan status uji.
  Jangan amend commit yang sudah di-push kecuali diminta pengguna. Commit
  lokal yang belum di-push boleh diperbaiki.
- Di manifest, tulis subjek dan isi dalam bahasa Indonesia sekitar 72 kolom.
  Batasi prefix versi pada topik khusus versi itu dan jangan mengulang
  versi di subjek. Untuk topik umum gunakan prefix seperti `docs:`, `tools:`,
  `manifest:` atau `agents:` tanpa label versi.
- Di kedua repo modul, gunakan bahasa Inggris, format commit kernel dan
  sekitar 72 kolom. Jangan tambahkan prefix atau akhiran versi port.
  Catat status build dan uji hanya di dokumentasi manifest dan laporan akhir.
- Untuk fork `common`, baca `README.md` pada revisi kernel tujuan. Ikuti
  [aturan ACK](.agents/skills/commit-message/SKILL.md#android-common-kernel)
  untuk prefix, asal patch, Change-Id, Bug dan Fixes. Pertahankan author,
  tanggal author dan seluruh trailer asli saat mengimpor patch.
- Di setiap repo kerja, pastikan sign-off lokal berikut muncul sekali.
  Sign-off penulis dan pengelola lain tetap dipertahankan.
  `Signed-off-by: Rama Bondan Prakoso <ramanarubp@gmail.com>`
- Gunakan identitas itu sebagai author commit baru dan committer semua
  commit. Author patch impor tetap yang asli. Jangan menambahkan
  `Co-Authored-By`, tautan sesi, atribusi alat atau tanda tangan
  kriptografis. Aturan ini mengesampingkan atribusi bawaan agen.
- Sebelum push, jalankan `checkpatch.pl` untuk setiap commit. Pesan commit
  wajib bebas error. Abaikan peringatan kode, `MAINTAINERS`,
  `FILE_PATH_CHANGES`, akhir baris DOS dan salah deteksi ejaan Indonesia.
- Sebelum push fork common, jalankan `tools/check-common-commits.py`
  melalui Python pada rentang commit baru. Khusus ACK, tambahkan
  `--ignore GERRIT_CHANGE_ID` pada checkpatch karena README mewajibkan
  tag itu. Periksa asal dan perubahan patch secara manual juga.
- Sebelum push manifest, jalankan `python3 tools/check-doc-links.py` dan
  seluruh tes dengan `python3 -B -m unittest discover -s tests`.
- **Langsung `git push` setelah commit dan pemeriksaan di atas bersih** untuk
  perubahan yang diminta, kecuali perubahan masih eksperimental, belum
  diverifikasi atau pengguna meminta untuk menahan push.

## 5. Dokumentasi dan bukti

- Kutip bukti log sebagai baris log. Pertahankan nama artefak, MD5 atau
  hash commit yang relevan. Jangan mencantumkan nama berkas log lokal,
  path mesin atau URL unduhan sementara di repo. Simpan log mentah,
  image dan artefak uji di luar repo.
- Untuk unduhan kandidat uji atau final 7.3 yang memenuhi §6, gunakan
  [ekspor boot](docs/7.3/build/ci.md#ekspor-image-boot). Berikan salinan
  `boot-x6871-rama982-<versi>-<YYYYMMDD-HHMM>[-ksu].img` dengan waktu
  pengemasan UTC dan SHA-256 lengkap. Pertahankan nama internal M4.
- Gunakan satu berkas per topik. Dahulukan ringkasan, status atau langkah
  kerja. Gunakan tabel ringkas untuk data padat. Hindari paragraf panjang,
  jargon tanpa konteks dan catatan serah terima yang sulit dipahami pembaca.
- Hanya [indeks dokumentasi](docs/README.md) yang boleh berada di akar
  `docs/`. Saat menambah, memindahkan atau menghapus dokumen, perbarui
  indeks dan tautan relatif, serta README dan AGENTS bila relevan.

| Lokasi | Isi |
|---|---|
| `docs/6.18/guides/` | Panduan build, repack, flash, porting dan SELinux khusus 6.18. Panduan build 7.3 ada di `docs/7.3/build/` |
| `docs/hardware/` | Pemetaan perangkat, DTB/DTBO stock dan unduhan referensi lintas versi |
| `docs/<versi>/STATUS.md` | Status pin aktif, hasil dan batas uji per varian, identitas dan hash image termasuk MD5. Untuk 7.3, simpan rekaman lama di `validation/history/`: paket dan boot di `builds.md`, uji driver di `drivers.md`. |
| `docs/<versi>/TRACKER.md` | Diagnosis dan syarat pelepasan patch. Pada [7.3](docs/7.3/README.md) gunakan indeks isu untuk menemukan uraian per subsistem. |
| `docs/<versi>/` | Rencana, progres teknis, keputusan dan panduan khusus profil |
| `docs/archive/<versi>/` | Riwayat bringup, rencana dan analisis yang sudah ditutup |

**Pemeliharaan 7.3**

- Mulai dari [panduan developer](docs/7.3/README.md). Catat prioritas
  dan dependensi di [urutan kerja](docs/7.3/PLAN.md#urutan-kerja), keputusan cabang di
  [PLAN](docs/7.3/PLAN.md) dan kontrak di [ABI](docs/7.3/ABI.md).
- Daftarkan ID di [indeks isu](docs/7.3/TRACKER.md). Simpan satu uraian
  di `subsystems/`, di dokumen fitur atau di `validation/` untuk kasus
  lintas subsistem. Ikuti [aturan ID dan bukti](docs/7.3/README.md#memelihara-isu).
  Pertahankan heading yang dipakai arsip. Arahkan tautan aktif langsung
  ke bagian utama. Indeks `docs/README.md` menautkan tiap dokumen aktif.
- Gunakan [matriks validasi](docs/7.3/validation/README.md) untuk
  prosedur bersama, dan simpan uji khusus di halaman subsistem.
  Simpan pembanding stock di `firmware/<target>/`. Pisahkan cara
  memperbarui pin di `experiment/7.3/MODULES.md` dari analisis dump.
- Saat memindahkan isu, jalankan `python3 -B -m unittest discover -s tests/docs`
  dan tes yang membaca Markdown. Pertahankan path
  `docs/7.3/subsystems/nomount.md` selama fitur ini berdiri sendiri.
  Bila dipindahkan, perbarui tes rujukan bersamaan.

**Bukti dan arsip semua profil**

- Bedakan pin sumber terbaru dan image yang benar-benar diuji. Tautkan
  `STATUS.md` dari dokumen lain tanpa menduplikasi hasil uji. Perbarui
  status di README utama hanya bila rilis atau peringatan pengguna berubah.
- Arsipkan fase yang selesai dan catat di indeks. Arsip yang sudah ditutup
  bersifat baca-saja, termasuk saat reorganisasi. Satu-satunya pengecualian
  adalah memperbaiki tujuan tautan rusak dalam commit tersendiri. Pertahankan
  teks tautan dan seluruh isi historis. Gunakan tautan relatif ke berkas
  yang dipindahkan. Untuk materi yang sudah dihapus atau diganti, gunakan
  permalink GitHub dengan SHA commit lengkap setelah memeriksa berkas dan
  judul pada revisi tersebut.
- Jalankan `python3 tools/check-doc-links.py` sebelum commit dokumentasi.
  Saat pin 7.3 berubah, perbarui `STATUS.md` dan `UPSTREAM.md` bersama.
  Tes `tests/docs/test_pins_73.py` membandingkannya dengan manifest dan
  `full.lock`.

## 6. Build, GKI, DTB/DTBO, dan image

- **Jangan pakai `/tmp`**. Gunakan `~/tmp` atau `$TMPDIR`.
- Build, repack dan validasi hanya untuk `TARGET_DEVICE` terdaftar di
  `kernel_device_modules-<KVER>/kernel/kleaf/devices/registry.bzl`.
  Jangan membangun, menguji atau mendukung baseline MTK generik
  (`mtk-base-latest`, `OVERLAYS=""` atau SoC tanpa profil perangkat).
  Jangan pakai hasilnya untuk rilis atau penilaian regresi X6871.
- Pisahkan workspace, prebuilt, cache, staging dan output eksperimen dari
  profil stabil. Jangan mencampur image dari generasi KMI atau set build
  yang berbeda.

### Sumber dan patch

- Gunakan `kernel/common` upstream pada pin SHA untuk profil stabil. Jaga checkout
  utama bersih. Jangan mengedit GKI untuk adaptasi modul atau KMI.
  **Satu-satunya pengecualian sementara** adalah patch kompatibilitas
  SELinux `firmware_load` yang diterapkan `setup.sh` di root hanya pada
  pin SHA yang ditentukan [panduan build stabil](docs/6.18/guides/BUILD.md#sebelum-mulai).
  Pengecualian ini tidak berlaku pada checkout utama eksperimen.
- Untuk profil yang mengunci fork, commit integrasi di repo kernel lalu
  perbarui pin manifest setelah commit tersedia di remote. Pertahankan
  checkout utama dan salinan build bersih pada SHA yang sama. Jangan
  menerapkan ulang patch yang sudah ada di fork. Terapkan patch Single Boot
  hanya saat pengemasan di salinan terisolasi. Bangun kernel dan modul
  eksperimen dari satu set sumber dan konfigurasi yang konsisten.
- Utamakan implementasi native. Periksa AOSP Gerrit sebelum membuat patch
  lokal. Bedakan usulan dari perubahan yang sudah masuk ke pin. Catat asal,
  revisi dasar, Change-Id dan patch set bila ada, alasan, dependensi,
  urutan dan syarat pelepasan. Bila pin atau seri berubah, uji penerapan
  dan pelepasan sesuai urutan seri pada salinan bersih. Hentikan jika
  terjadi konflik.
- **Commit modul sebelum repack final.** Setelah uji kompilasi lulus,
  commit perubahan di repo modul terlebih dahulu. Pastikan sumber bersih
  dan `.buildinfo` mencatat hash commit final serta `kernel_dirty_files=0`
  yang sesuai dengan status build.

### ABI dan penandatanganan

- **Wajib lulus ABI 8/8 sebelum uji perangkat atau rilis.** Jalankan
  verifier profil pada modul yang benar-benar dikemas. Rilis publik
  memerlukan **8/8 ABI resmi AOSP**. Catat ABI resmi **NOT RUN** bila
  acuan resmi belum tersedia.
- Isolasi image eksperimen tahap pengemasan untuk pemeriksaan lokal.
  **Jangan flash atau merilis image tahap ini.** Untuk semua perubahan
  7.3 termasuk kandidat final, gunakan [satu build terverifikasi](docs/7.3/build/README.md#uji-lokal-dengan-satu-build)
  dengan audit statis dan **8/8 lokal** pada paket yang sama. Gunakan
  kembali satu direktori output untuk semua iterasi dan uji host.
  Gunakan hanya salinan hasil ekspor untuk uji perangkat.
- Gunakan ekspor, symvers dan STG build aktif. Jangan membangkitkan
  allowlist dari kandidat saat audit. Bila pin, konfigurasi atau patch
  `common` berubah, wajib tinjau selisih terhadap dump build sebelumnya
  dengan `stgdiff`. Laporkan pembanding Gerrit secara terpisah.
- Periksa generasi KMI, simbol dan CRC (`modversions`) modul OOT.
  Dengan `modversions`, perbedaan string `vermagic` saja tidak menentukan
  kompatibilitas. [Verifier GKI](tools/verify-kmi-abi.py) memeriksa generasi
  KMI, ukuran halaman dan flag secara default. Opsi `--strict-vermagic`
  mewajibkan kecocokan persis. Ikuti syarat verifier tiap profil.
- Untuk GKI lokal dengan kunci sementara, `boot` dan `system_dlkm` wajib
  berasal dari satu build. Jangan memasukkan modul GKI terproteksi ke
  `vendor_boot`, `vendor_dlkm` atau `odm_dlkm`. Pada Single Boot,
  pertahankan trailer tanda tangan PKCS#7 Kleaf pada modul tersebut.

### DTB/DTBO stock

- Gunakan hanya DTB dan DTBO stock. Jangan mengubah `dtbo.img` stock
  atau membuat image dari DT di tree modul.
- Saat repack `vendor_boot`, pertahankan DTB dan bootconfig identik per
  byte dengan stock atau basis packer. Pertahankan `vendor_ramdisk01`
  dari basis recovery.
- Biarkan node yang dinonaktifkan di stock tetap nonaktif. Jangan menambah
  node, zona thermal, event GCE atau kanal CMDQ di luar stock.
  Perbaiki driver atau HAL.

## 7. Porting ke versi kernel baru

- Jangan menyalin header dari `common` ke repo OOT selama header masih
  tersedia. Ekspos lewat Kleaf. Batasi `kernel/kleaf/ack_headers.bzl`
  pada header privat yang benar-benar disertakan modul aktif. Tambahkan
  jalur include hanya ke target yang membutuhkan.
- Verifikasi perangkat keras terhadap DT, modul stock dan referensi biner
  kernel target. Nonaktifkan fitur perangkat keras yang tidak ada di X6871.
- Jangan mendefinisikan ulang struct privat dari berkas C di `common`.
  Untuk salinan yang sudah ada di driver aktif, wajib verifikasi kesamaan
  layout setiap kali menaikkan versi kernel.
- Jangan menambahkan *compat shim* pada cabang kode yang tidak aktif.
  Periksa apakah kode dikompilasi dan dipakai X6871 sebelum mengubahnya.
- Untuk porting dan perubahan modul, jalankan `tools/check-private-structs.py`.
  Sebelum uji boot pada versi mayor baru, wajib jalankan juga
  `tools/scan-cfi-tracepoints.py`, tinjau perubahan semantik API yang luput
  dari compiler (termasuk `static inline` dan macro di `common`) dan
  pastikan verifier ABI profil lulus 8/8.
- Audit kesetaraan fitur eksperimen terhadap profil stabil dan kebutuhan
  firmware X6871, termasuk modul opsional dan konsumennya. Pertahankan
  Rust Binder pada profil yang menggunakannya. Periksa prototipe, titik
  panggil, registrasi, penguncian dan masa hidup objek. Jangan memakai
  stub atau mematikan fitur hanya agar kompilasi lulus.
- Pertahankan kemampuan melepas modul opsional beserta dependensinya
  secara bersih di profil cadangan. Catat dampak pada konsumen.
  Pertahankan ABI ioctl userspace vendor stock. Bila perlu, nonaktifkan
  fitur MM opsional yang berbenturan.
- Perubahan C OOT tidak boleh menambah peringatan compiler. Perbaiki
  penyebabnya tanpa membungkam peringatan. Jangan menambah `BUG()` atau
  `BUG_ON()`. Gunakan `WARN_ON_ONCE()` dengan pemulihan, `pr_warn_once()`
  untuk jalur yang dapat dipicu userspace, dan `BUILD_BUG_ON()` untuk
  asersi saat kompilasi. Utamakan `IS_ENABLED()` atau `__maybe_unused`
  bila sesuai.
- Periksa cleanup tiap jalur error. Pisahkan label `goto` sesuai sumber
  daya yang harus dilepas. Bedakan locking dan refcounting lintas thread.
  Jelaskan memory barrier, aturan lock dan kode yang tidak intuitif.

## 8. Repo, cabang dan backup

- Repo kerja bersama adalah `x6871-kernel-manifest` di `main` serta
  `alps-kernel_device_modules` dan `alps-vendor_mediatek_kernel_modules`.
  Ikuti cabang dan pin dalam manifest serta rencana profil. Bila profil
  memakai fork kernel, gunakan repo fork untuk perubahan `common`.
  Sinkronkan checkout Repo ke SHA terkunci dan simpan pekerjaan cabang
  secara terpisah. Pertahankan riwayat lama di `backup/*`.
- Sesi cloud bekerja dan push di cabang yang ditetapkan untuk sesi itu.
  Jangan push ke `main` atau membuat pull request tanpa permintaan pengguna.
- Jangan memulai GitHub Actions atau menambah pemicu otomatis pada workflow,
  seperti `push`, `pull_request` atau jadwal, tanpa permintaan pengguna.
- Commit sumber modul langsung di repo device atau vendor. Jangan menyimpan
  patch modul di manifest. Untuk profil dengan berkas pengunci, ikuti alur
  pembaruan commit dan tree setelah revisi tersedia di remote.
- Simpan eksperimen di `experiment/<versi>/`. Tempatkan hanya skrip utama,
  konfigurasi, manifest dan dokumen di akar profil. Simpan alat bantu dan
  verifier di `tools/` profil, uji host yang perlu salinan build di
  `tests/` profil dan unit test lintas profil di `tests/` akar repo.

## 9. Pengujian dan pelaporan

- **Build, audit statis, ABI lokal 8/8 dan uji boot tetap wajib.**
  Tunda pengujian fungsional sampai muncul bug yang benar-benar terasa.
  Pertahankan checklist fungsional sebagai panduan regresi saat itu.
- Uji regresi profil terdampak. Bedakan bukti kompilasi, integrasi, boot
  dan fungsi perangkat. Nyatakan pemeriksaan yang belum dilakukan secara
  eksplisit di laporan akhir dan dokumen terkait.
- Bandingkan modul dengan kernel dari build yang sama. Dokumentasikan
  selisih terhadap GKI `stock`. Pisahkan hasil audit satu build, verifikasi
  lokal, pembanding Gerrit dan ABI resmi (§6).

Gunakan [find-siblings](.agents/skills/find-siblings/SKILL.md) untuk mencari
bug serupa, [find-fixes](.agents/skills/find-fixes/SKILL.md) untuk memeriksa
tag `Fixes:` dan [commit-message](.agents/skills/commit-message/SKILL.md)
untuk menyusun atau meninjau pesan commit. Isinya disimpan di `.agents/skills/`.
`.claude/skills` hanya symlink agar Claude Code memuat skill yang sama.

## 10. Checklist agen

- [ ] Cabang modul dan workspace sesuai profil (§8).
- [ ] Perubahan terbatas pada topik yang diminta.
- [ ] Checkout utama `common` bersih kecuali satu patch yang diizinkan di §6. Patch eksperimen terisolasi.
- [ ] Bila pin atau seri berubah, urutan, dependensi, penerapan dan pelepasan patch sudah diuji.
- [ ] Hasil regresi, selisih fitur serta status ABI lokal dan upstream tercatat (§9).
- [ ] DTB/DTBO stock utuh tanpa tambahan node, zona, event atau kanal.
- [ ] Build/repack stabil dan kandidat uji perangkat lulus ABI 8/8. Image tahap pengemasan eksperimen tetap terisolasi (§6).
- [ ] Porting dan perubahan modul memenuhi aturan header, struct privat dan shim serta lulus audit yang diwajibkan di §7.
- [ ] Kode C OOT tidak menambah peringatan compiler, `BUG()` atau `BUG_ON()`. Berkas baru memiliki SPDX.
- [ ] Perbaikan dan analisis memakai commit baru kecuali pengguna meminta amend.
- [ ] Bahasa, prefix dan sign-off commit sesuai §4.
- [ ] Checkpatch melaporkan 0 error pada pesan setiap commit.
- [ ] Bukti log dikutip tanpa nama log lokal, path mesin atau URL sementara.
- [ ] Dokumen aktif mudah dipindai dan mendahulukan status atau langkah utama.
- [ ] Struktur dokumen dan indeks sesuai §5.
- [ ] Dokumen aktif terindeks. Tautan lokal dokumen aktif dan arsip lulus `tools/check-doc-links.py`.
- [ ] Pemeriksaan yang belum dilakukan dinyatakan di laporan akhir dan dokumen terkait.
