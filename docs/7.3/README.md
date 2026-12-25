<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 7.3 · Panduan developer

**Eksperimen Single Boot untuk firmware lengkap 165SP09.** Periksa
[syarat firmware dan slot](firmware/165SP09/README.md#sebelum-memasang) sebelum memasang
image. [Firmware 155](firmware/165SP09/README.md#uji-boot-pada-firmware-155) hanya untuk uji boot.
Profil stabil [6.18-lts](../6.18/STATUS.md) tetap terpisah.

| Saya ingin… | Mulai di sini |
|---|---|
| Menelusuri gejala | [Indeks isu](TRACKER.md), [syarat lepas patch](TRACKER.md#patch-kompatibilitas-sementara) dan [riwayat investigasi](../archive/7.3/TRACKER-HISTORY.md) |
| Memeriksa kandidat | [Pin dan hasil per varian](STATUS.md), [audit satu build](build/README.md#uji-lokal-dengan-satu-build) |
| Membandingkan stock | [Sumber dump](firmware/165SP09/SOURCES.md), [perubahan modul](firmware/165SP09/MODULES.md), [DTB dan DTBO](firmware/165SP09/DT.md) |
| Melanjutkan dari server lain | [Langkah serah terima](#lanjut-di-server-lain), [urutan migrasi](firmware/165SP09/MIGRATION.md#papan-progres) |

## Navigasi teknis

| Bidang | Uraian dan tindakan |
|---|---|
| Prioritas | [Urutan kerja](PLAN.md#urutan-kerja), [integrasi M3–M5](PLAN.md#integrasi-dan-pengemasan), [aturan ABI](ABI.md) |
| Diagnosis | [GPUEB](subsystems/gpu.md), [thermal](subsystems/thermal.md), [FPSGO](subsystems/fpsgo.md), [display](subsystems/display.md), [sentuhan](subsystems/touch.md), [pengisian](subsystems/charging.md), [kamera](subsystems/camera.md), [sensorhub](subsystems/sensor.md), [audio](subsystems/audio.md) |
| Upstream | [Perubahan Linux di fork common](UPSTREAM.md) · commit per subsistem dan cakupan uji. [Merge Linux stable](LTS-MERGE.md) · konflik dan hasil per rilis |
| Kernel | [Scheduler](subsystems/scheduler.md), [Binder](subsystems/binder.md), [memori](subsystems/memory.md), [NoMount](subsystems/nomount.md), [Droidspaces](subsystems/droidspaces.md) |
| Validasi | [Matriks uji](validation/README.md), [boot dan recovery](validation/boot.md), [regresi gabungan](validation/regression.md), [riwayat paket](validation/history/README.md) |
| Firmware | [Inventaris 548 modul](firmware/165SP09/MODULE-INDEX.md), [UFS](firmware/165SP09/MODULES.md#penyimpanan-dan-urutan-pemuatan), [konektivitas](firmware/165SP09/MODULES.md#konektivitas-dan-modul-lain) |

## Lanjut di server lain

1. Dari root manifest, periksa `git status --short --branch` dan `git rev-parse HEAD`.
   Cocokkan [cabang](PLAN.md#keputusan-repositori-dan-cabang), revisi `common` di
   [XML](../../experiment/7.3/local_manifest-7.3.xml), commit dan tree kedua repo
   modul di [full.lock](../../experiment/7.3/full.lock), serta [target firmware](../../experiment/7.3/firmware.env).
2. Bedakan checkout lokal, paket yang dikemas dan image yang dipasang. Cari
   kombinasi sumber, varian, hash dan slot di [status](STATUS.md). Nama berkas
   yang sama dapat berisi paket berbeda.
3. Buka isu terkait. Catat bukti baru bersama revisinya dan tinggalkan satu
   langkah berikutnya yang dapat diuji. Pertahankan hasil paralel beserta
   konteksnya bila dua server menguji revisi berbeda.

## Perangkat kerja

- [Skrip profil](../../experiment/7.3/README.md) dan [cara memperbarui pin modul](../../experiment/7.3/MODULES.md)
- [Build di server sementara](build/ci.md#server-sementara), [GitHub Actions](build/ci.md#github-actions) dan [ekspor](build/ci.md#ekspor-image-boot)
- [Bukti fase lama](../README.md#arsip-73-archive73) dan [aturan kontribusi](../../AGENTS.md#5-dokumentasi-dan-bukti)

## Memelihara isu

1. Cari gejala, modul atau simbol di [tracker](TRACKER.md). Sebelum
   menambah ID, periksa cabang terbaru dan gunakan nomor berikutnya
   dalam subsistem. Pertahankan nomor yang sudah dipakai. Untuk rujukan
   lintas profil, sertakan versi seperti `7.3/GPU-001`.
2. Gunakan judul tetap seperti `### GPU-001`. Tulis gejala dan tahap
   tepat di bawah judul. Catat jalur aktif, kondisi pemicu, bukti stock,
   hipotesis, keputusan, commit dan konfigurasi bila diketahui. Beri
   tautan ke [hasil per kandidat](STATUS.md), langkah pembeda berikutnya
   dan syarat penutupan atau pelepasan patch. Lihat [contoh](subsystems/gpu.md#gpu-002).
3. Tambahkan tautan langsung ke ID di tracker beserta tahapnya. Saat tahap
   berubah, perbarui halaman isu dan tracker bersama. Hubungkan isu terkait
   dengan tautan. Perbarui [indeks umum](../README.md) untuk halaman baru.
   Uji tautan lama dan pastikan ID tetap unik.

| Tahap | Kapan dipakai |
|---|---|
| Terbuka | Gejala atau selisih diketahui, cakupan masih terbatas. |
| Diselidiki | Ada hipotesis dan pemeriksaan yang membedakan penyebab. |
| Diterapkan | Perubahan dapat ditelusuri ke sumber dan konfigurasi. |
| Dipantau | Ada bukti awal dan masih ada kondisi yang belum diuji. |
| Selesai | Bukti tertaut memenuhi kriteria isu. Buka kembali jika ada regresi. |
| Ditunda | Alasan, risiko tersisa dan syarat membuka kembali tercatat. |

## Memelihara dokumentasi

Aturan ini melengkapi [aturan dokumentasi bersama](../../AGENTS.md#5-dokumentasi-dan-bukti).

- Catat prioritas dan dependensi di [urutan kerja](PLAN.md#urutan-kerja),
  keputusan cabang di [PLAN](PLAN.md) dan kontrak di [ABI](ABI.md).
- Simpan satu uraian isu di `subsystems/`, di dokumen fitur atau di
  `validation/` untuk kasus lintas subsistem. Daftarkan ID di
  [tracker](TRACKER.md) menurut [aturan isu](#memelihara-isu). Pertahankan
  heading yang dipakai arsip. Arahkan tautan aktif langsung ke bagian utama.
- Gunakan [matriks validasi](validation/README.md) untuk prosedur bersama,
  dan simpan uji khusus di halaman subsistem. Simpan pembanding stock di
  `firmware/<target>/`. Pisahkan [cara memperbarui pin](../../experiment/7.3/MODULES.md)
  dari analisis dump.
- Saat pin berubah, perbarui [STATUS](STATUS.md). Ubah [UPSTREAM](UPSTREAM.md)
  hanya bila patch bertambah atau dilepas. Tes `tests/docs/test_pins_73.py` membandingkannya dengan manifest
  dan `full.lock`.
- Saat memindahkan isu, jalankan `python3 -B -m unittest discover -s tests/docs`
  dan tes yang membaca Markdown. Pertahankan path `subsystems/nomount.md`
  selama fitur ini berdiri sendiri. Bila dipindahkan, perbarui tes rujukan
  bersamaan.

## Firmware dan versi berikutnya

Tambahkan direktori `firmware/<target>/` untuk pasangan dump baru.
Catat sumber, dukungan, kontrol, bukti slot dan uji yang perlu diulang.
Pertahankan [acuan 165SP09](firmware/165SP09/README.md) pada konteks asal.
Jika beberapa profil memakai fakta dump yang sama, gunakan satu acuan
bersama di `docs/hardware/`. Keputusan port dan hasil tetap per profil.
Pada kernel berikutnya tinjau ulang jalur driver, patch dan ABI. Mulai
dengan status belum diverifikasi sampai ada bukti pada pin baru.
