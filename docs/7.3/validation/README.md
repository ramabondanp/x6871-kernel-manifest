<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Memilih pemeriksaan 7.3

[Status kandidat](../STATUS.md) · [Identitas target](../firmware/165SP09/README.md) · [Kontrak ABI](../ABI.md)

Mulai dari [pengujian tanpa perangkat](#pengujian-tanpa-perangkat).
Pilih prosedur sesuai perubahan dan bukti yang diperlukan.

| Perubahan atau gejala | Prosedur | Bukti yang dicari |
|---|---|---|
| Manifest, dokumentasi | Dari root manifest jalankan `python3 -B tools/check-doc-links.py` dan `python3 -B tools/run-tests.py` | Tautan dan indeks lengkap. Catat tes gagal atau dilewati. |
| Fork, seri patch, ABI | [Pin](../../../profiles/7.3/MODULES.md), [verifikasi ABI](../build/audit.md#verifikasi-abi-lokal) | Sumber tepat, impor tercakup, `report.json` sesuai paket, delta STG ditinjau |
| UAPI dan kesetaraan fitur | [Audit fitur dan UAPI](../build/audit.md#audit-fitur-dan-uapi) | JSON selisih, perintah/flag/daftar muat cocok; batas statis dicatat |
| Relink, pemulihan output | [Relink](../build/single-boot.md#relink) dan [iterasi](../build/README.md#iterasi-berikutnya) | Hash paket, aturan invalidasi, ukuran dan pembanding |
| Panic, boot ARM64 dan stres kernel | [QEMU ARM64](qemu.md) | PID 1, swap ZRAM, Binder, KUnit, muat seluruh modul paket, jejak panic dan lokasi kode |
| Init, firmware, VINTF | [Host dan recovery](boot.md#pemeriksaan-firmware-m61), [VINTF](boot.md#bootloop-vintf-android-16) | Urutan muat, deteksi input, PID stabil dan boot selesai |
| MT6375 atau sensor kamera | [Uji bersama](regression.md#uji-host-mt6375-dan-suhu-kamera) | Timer, kontrak PD dan pembacaan sensor dengan runtime PM |
| Pematian daya saat baterai habis | [CHG-006](../subsystems/charging.md#chg-006) | Sinkronisasi filesystem selesai sebelum daya dimatikan |
| Audio USB digital | [AUDIO-003](../subsystems/audio.md#audio-003) | Daftar laju ALSA, tujuan permintaan dan pembatalan transfer |
| Beban saat scroll | [SCHED-003](../subsystems/scheduler.md#sched-003) | Ambang SBE per laju layar dan pelepasan permintaan CPU |
| Governor dan wakeup | [SCHED-004](../subsystems/scheduler.md#sched-004) | Urutan hook, kunci batas laju dan task tertunda |
| VideoGo dan codec | [Uji laju adaptif](regression.md#vgo-001) | Ambang awal dan setelah pembaruan, hitungan decoder saat sesi ditutup |
| Kamera dan JPEG | [Teardown](../subsystems/camera.md#uji-host-teardown-jpeg) | Cleanup setelah probe gagal dan remove berulang |
| DRM, MML atau panel | [Uji silang](regression.md#layar-dan-daya) | Fence dan lock per CRTC, urutan doze dan kecerahan |
| GPUEB atau thermal | [Tabel limiter](../subsystems/gpu.md#gpu-001), [pembanding thermal](../subsystems/thermal.md#therm-001), [sensor LVTS](../subsystems/thermal.md#therm-002) | Sinkronisasi waktu, profil, clock saat aktif dan batas efektif |
| Scheduler dan Binder | [Simulasi UX](../subsystems/scheduler.md#simulasi-transsion-ux), [audit scheduler](../subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs) | Siklus tag dan VIP, seri hook, KCFI dan layout `rq` |
| Reclaim dan VFS | [Alokasi swap](../subsystems/memory.md#uji-host-tabel-swap), [NoMount](../subsystems/nomount.md#uji-host-nomount) | Bandingkan allocator, periksa prototipe VFS dan jalankan aturan NoMount di VM sebelum uji perangkat |
| Storage dan jaringan | [Cakupan M7](regression.md#penyimpanan-dan-konektivitas) | Model UFS, transfer, firmware radio dan koneksi |

## Pengujian tanpa perangkat

Tentukan perilaku yang ingin dibuktikan, lalu pilih metode yang bisa
memicunya. Bedakan uji host yang menjalankan fungsi di ruang pengguna
dari uji VM yang menjalankan kernel di mesin virtual. Keduanya bisa
dilakukan di server cloud.

| Pertanyaan | Metode | Batas bukti |
|---|---|---|
| Apakah konfigurasi dan pemanggil masih sesuai? | Gunakan analisis statis untuk memeriksa pin, konfigurasi aktif, API dan jalur pemanggilan. | Kode yang ada di sumber belum tentu dieksekusi. |
| Bagaimana fungsi menangani masukan batas atau kegagalan? | Jalankan unit test atau [simulasi host](../../../profiles/7.3/tests/README.md#menulis-uji-regresi) dengan fungsi asli dan efek samping yang bisa diamati. | Hasil berlaku untuk masukan dan layanan yang dimodelkan. |
| Apakah akses paralel atau pelepasan objek memicu kegagalan di kernel? | Jalankan kernel di QEMU dengan beban dan pemeriksa yang sesuai. | Catat arsitektur, konfigurasi, durasi dan pengulangan. Satu putaran bersih belum menyingkirkan kemungkinan race. |
| Apakah modul cocok dengan kernel yang dikemas? | Jalankan [build penuh ARM64 dan audit lokal 8/8](../build/README.md#uji-lokal-dengan-satu-build) pada paket yang sama. | Kelulusan ABI belum membuktikan boot. |
| Apakah X6871 boot dan hardware bekerja? | [Uji boot pada slot terverifikasi](boot.md) dan uji fungsi terarah saat ada gejala. | Kaitkan hasil dengan varian dan firmware yang diuji. |

Untuk perubahan pada dokumentasi dan skrip manifest, mulai dengan tes
di akar repo. Gunakan QEMU bila perilaku bergantung pada kernel yang
sedang berjalan atau prosedur subsistem mewajibkannya. Kandidat rilis
tetap mengikuti [syarat rilis publik](../ABI.md#syarat-rilis-publik).

- **Panel RM69220.** [Simulasi panel](../subsystems/display.md#uji-host-panel-rm69220)
  dapat memeriksa perintah gamma untuk kedua sisi. Untuk memastikan
  warna layar setelah restart, amati panel fisik sebelum layar dimatikan
  dan dinyalakan kembali.
- **NoMount.** Pemeriksaan API VFS tidak menjalankan operasi berkas.
  Saat `fs/nomount` atau pin `common` berubah, ulangi
  [uji VM NoMount](../subsystems/nomount.md#uji-host-nomount). Kernel
  x86_64 di QEMU menjalankan operasi `mmap`, akses paralel dan pelepasan
  filesystem pada disk uji. Periksa reboot Android di perangkat secara terpisah.

### Mencatat hasil uji

Untuk bug, bandingkan revisi lama dan baru dengan konfigurasi, beban dan
pemicu yang sama. Catat perintah, hasil yang diharapkan dan yang diamati.
Jika gejala tidak muncul pada revisi lama, tulis **tidak tereproduksi**. Jika tes
tidak dijalankan, tulis **NOT RUN** beserta alasannya. Sebutkan langkah
di perangkat yang masih diperlukan. Simpan prosedur di halaman subsistem
dan [hasil kandidat](#mencatat-satu-kandidat) di status.

## Lingkungan uji host

Gunakan Bash dan Python 3.10+ dari [workspace tersinkronisasi](../build/README.md#menyiapkan-workspace).
Di `ws`, tetapkan `MANIFEST_ROOT` ke path absolut checkout manifest.

```bash
profil="${MANIFEST_ROOT:?Tentukan root manifest}/profiles/7.3"
export TMPDIR="$(dirname "$PWD")/tmp"
```

Daftar skrip simulasi host per subsistem beserta input utamanya ada di
[indeks simulasi 7.3](../../../profiles/7.3/tests/README.md).

Pastikan `out` menunjuk [direktori output](../build/README.md#iterasi-single-boot-kernelsu-73)
yang dipilih. Jika kosong, blok ini memakai lokasi bawaan.

```bash
out="${out:-../out-7.3}"
lab="$out/lab"
work="$out/work"
audit="$out/audit"
```

**Memeriksa kandidat yang sudah dibangun.** Gunakan langsung direktori
dari build itu. Audit memerlukan `lab` dan `work`,
sedangkan ekspor memerlukan laporan audit dari build yang sama.
Jangan menyegarkan sumber di tengah pemeriksaan kandidat.

### Menyiapkan sumber untuk simulasi

Lewati langkah ini bila lab `full` sudah sesuai pin dan konfigurasi.
Jika perlu menyelaraskan sumber, **[ekspor image](../build/ci.md#ekspor-image-boot) yang ingin disimpan dan
salin laporan audit ke luar output lebih dahulu**. Walaupun tidak
mengompilasi kernel, tahap `source` menghapus `audit/` dan dapat mengganti
`work/` atau `lab/` saat pin, patch atau toolchain berubah.

Jalankan sekali dari `ws`. Sertakan `--ccache` bila build sebelumnya memakainya.

```bash
"$profil/build.sh" source "$out"
```

Setelah pergantian pin, jalankan [build lengkap](../build/README.md#iterasi-single-boot-kernelsu-73)
sebelum menilai paket. Jangan memasangkan hasil lama dengan lab baru.

## QEMU ARM64

[Panduan QEMU](qemu.md) menjalankan `Image` hasil build di mesin virtual
sebelum dipasang di HP. Untuk setiap build, jalankan mode `boot` dan
`stress`. Tambahkan `modules` dan `loader` bila pin kernel, driver atau
daftar modul berubah. [Tabel mode](qemu.md#memilih-mode) memuat pilihan lain.
Kelulusan di VM tidak membuktikan hardware X6871 berfungsi.

## Mencatat satu kandidat

Buat entri di [status](../STATUS.md#pin-aktif-dan-bukti-per-varian)
per kombinasi sumber dengan baris terpisah per varian. Pindahkan rekaman
yang tergantikan ke [riwayat](history/README.md) sambil mempertahankan tautan.

- Waktu UTC, manifest, tiga SHA, mode build, rilis dan Build ID.
- Nama ekspor, ukuran, SHA-256, MD5 dan lokasi bukti permanen.
- Kompilasi, audit statis, ABI lokal, pembanding STG dan ABI resmi secara terpisah.
- Model, ROM, asal bukti firmware, slot, boot, recovery, fungsi dan ID isu.

Tulis “belum diketahui” beserta bukti yang kurang. Jangan menyimpulkan
hasil varian lain dari satu log atau mengandalkan tautan CI sementara.
