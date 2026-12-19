<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Status Linux 7.3 LTS

**[Migrasi 165SP09](sp09/README.md) · Belum ada kandidat terverifikasi pada firmware target.**
Hasil uji terdahulu tidak meluluskan seri baru. Periksa
[syarat firmware](sp09/README.md#sebelum-memasang) sebelum pemasangan.

**Sumber aktif · [Transsion UX](#transsion-ux) · Belum ada image baru**

[Pin full](../../experiment/7.3/full.lock) memakai device `ee3f0ec681ab`,
vendor `25ed5c2709f4` dan common `01edf3f5566f`. Lab dengan seri swap
yang sama dapat memakai [build inkremental](BUILD.md#iterasi-berikutnya).

## Transsion UX

Profil `full` menambahkan `trans_sched.ko` setelah `scheduler.ko`.
Lihat [cakupan port](TRACKER.md#transsion-ux) dan
[cara mengulang simulasi](BUILD.md#simulasi-transsion-ux).

| Pemeriksaan | Hasil |
|---|---|
| Kebijakan UX | GCC dan Clang masing-masing cocok dalam 8.473 perbandingan per firmware dengan blok ARM64 stock 165SP09 dan 155SP20. Termasuk 1.681 pasangan prioritas saat task bangun. |
| Driver di host | ASan dan UBSan lulus untuk 10 ioctl, batas entri, pemakaian ulang PID, pelepasan referensi, keputusan VIP dan kondisi proxy. RCU disimulasikan secara sinkron. |
| Objek ARM64 terpisah | `ux.o`, `sched_main.o` dan `vip.o` dikompilasi dengan header lab dan flag device lokal tanpa peringatan baru. ID KCFI pemanggil dan callback cocok untuk dequeue dan wakeup. |
| Integrasi sumber | Persiapan lab lulus untuk 52 proyek, termasuk penerapan dan pelepasan seri common. Pemeriksaan struktur privat, header dan 127 tes manifest lulus. |
| Batas uji | Belum ada build penuh, audit modul hasil link, ABI lokal 8/8, ABI resmi, boot atau uji HAL di perangkat. Konkurensi RCU, latensi, daya dan suhu belum diukur. |

## MT6375 dan suhu kamera

Pengujian berikut memakai device `dba60751dcc4` dan vendor `25ed5c2709f4`.

| Pemeriksaan | Hasil |
|---|---|
| [MT6375](TRACKER.md#penolakan-suspend-oleh-mt6375) | Pada simulasi alarm langsung kedaluwarsa, fungsi lama melewatkan event dan menyisakan penghitung 1 dengan hasil suspend −16. Fungsi baru menangani 1.000 event PE_IDLE dan mengembalikan penghitung ke nol. Event dan transaksi aktif tetap menahan suspend. |
| [Suhu kamera](TRACKER.md#suhu-kamera-utama) | Konversi 256 kode sesuai SP20. Uji mencakup kamera nonaktif, bus SCP, kunci sibuk, transfer pendek, kegagalan I²C serta kedua varian runtime PM. |
| [Uji host](BUILD.md#uji-host-mt6375-dan-suhu-kamera) | Lulus dengan GCC, Clang, ASan dan UBSan. Uji menyimulasikan alarm, perangkat dan konkurensi. |
| Integrasi sumber | Lab baru lulus persiapan 52 proyek, pemasangan dan pelepasan seri common, pemeriksaan struktur privat dan header, uji panel serta model swap. |
| Batas uji | Belum ada build kernel atau modul, pemeriksaan KCFI, ABI lokal 8/8, ABI resmi, boot atau uji perangkat pada pin ini. Dampak pada suspend dan data suhu fisik belum terukur. |

## Tabel swap

[Perubahan pada allocator](TRACKER.md#alokasi-tabel-swap) memakai pin
common `01edf3f5566f` dengan seri baru. **Gunakan lab dan work baru**
untuk [build pertama](BUILD.md#uji-host-tabel-swap) jika lab lama belum memakai seri ini.

| Pemeriksaan | Hasil |
|---|---|
| Persiapan | `prepare-full.sh` memverifikasi 52 proyek dan kedua pin modul, memasang, melepas dan memasang ulang seri di lab baru. |
| Model host | GCC dan Clang lulus 12 kasus per varian, dengan dan tanpa patch lokal. ASan dan UBSan juga lulus. Pada simulasi yang hanya memiliki halaman bebas di PCP lokal, percobaan kedua berhasil dengan patch lokal. Ketika PCP kosong dan alokasi tetap gagal, cluster kembali ke daftar bebas. |
| Batas uji | Penguncian, alokasi dan isi PCP disimulasikan. Build kernel, KCFI, ABI lokal 8/8, ABI resmi, boot, frekuensi kegagalan dan latensi reclaim di perangkat belum diuji untuk seri ini. |

## Panel RM69220

Device `aae55a8d79be` memulihkan [kecerahan khusus AOD](TRACKER.md#aod-terlalu-redup).
Uji host GCC, Clang, ASan dan UBSan lulus untuk format sysfs SP20
`lcm_doze_backlight:3;5;7;27;`, kegagalan pendaftaran dan pemilihan
callback. Pada simulasi bangun lebih awal, CRTC sudah keluar doze
sementara DSI masih dalam doze. Urutan aktual dan kecerahan fisik belum
diukur pada perangkat.

Perbaikan sebelumnya masuk pada device `381cd3a9ec01`. Perubahan sejak
`f98ab99b6b96` memulihkan pengiriman kecerahan lewat jalur LED saat
doze. Urutan daya, RDIS, pengaturan Iris dan kurva kecerahan tetap.

Pengujian callback di host mereproduksi [regresi AOD dan saat bangun](TRACKER.md#aod-gelap-dan-layar-sulit-dibangunkan).
Tabel menunjukkan kode DCS `0x51` untuk input AOD 12 dan input bangun 1062.

| Revisi device | AOD | Bangun sebelum keluar doze | Bangun setelah keluar doze |
|---|---:|---:|---:|
| `e81d080fd843`, `d55340632481`, `27404ca58ddd` | 10 | 911 | 911 |
| `179af7855857`, `f98ab99b6b96` | Tidak dikirim | Tidak dikirim | 862 |
| `381cd3a9ec01` | 13 | 862 | 862 |
| `aae55a8d79be` | 62 | 862 | 862 |

| Pemeriksaan | Hasil pada sumber aktif |
|---|---|
| Persiapan | `prepare-full.sh` lulus di lab baru. Pin 52 proyek cocok, commit dan tree modul sesuai, seri common dapat dipasang dan dilepas. |
| [Uji panel di host](BUILD.md#uji-host-panel-rm69220) | Lulus untuk kedua urutan saat bangun, termasuk bangun setelah FOD, 5.120 input kecerahan dan alpha FOD, ambang AOD, peredupan, simulasi regulator dan RDIS. Hash 126 entri inisialisasi serta 504 pasangan alpha cocok dengan SP20. Urutan DSI dan Iris diperiksa di sumber. |
| [Paralelisme M3](BUILD.md#paralelisme-m3) | Uji host dengan simulasi Kbuild mencakup pembagian job, urutan tahap, kegagalan, audit terpisah dan kompatibilitas lab sebelumnya. Durasi build kernel belum diukur. |
| Regresi | Seluruh 124 tes manifest lulus, termasuk 88 tes profil 7.3. Uji host Binder, firmware dan inisialisasi serta pemeriksaan struktur privat dan header lulus. |
| Integrasi | Build kernel dan modul, audit artefak, KCFI, ABI lokal 8/8, ABI resmi, boot dan pengujian perangkat belum dijalankan. |

Uji host tidak mengukur tegangan atau respons layar. Penyebab
[garis dan gambar bergerak](TRACKER.md#garis-dan-gambar-bergerak) masih
terbuka. Sebelum perubahan swap, pengguna melaporkan AOD kembali normal
dan gangguan gambar belum berulang. Log 7.3.5 mencatat enam kali masuk
doze dengan level 12 dipetakan ke 13, autentikasi FOD dan layar kembali
`ON`. Hash image dan revisi modul perangkat belum dicocokkan.

## Kandidat D9

D9.1–D9.4 sudah masuk repo device. Audit D9.5 mempertahankan afinitas
cluster MTK dan siklus governor `sugov_ext`. [Integrasi D9.6](SCHED-DVFS-PLAN.md#integrasi-d96)
lulus build gabungan dan audit lokal.
**Image D9.6 KernelSU lulus uji boot dan UI di perangkat pada 18 Desember 2026.**

| Komponen | Sumber atau hasil |
|---|---|
| Kernel | 7.3.5 LTS, arm64 4 KiB, KMI 0 · [pin common](../../experiment/7.3/local_manifest-7.3.xml) `01edf3f5566f` |
| Pin modul D9.6 | device `e81d080fd843` · vendor `1ae0e195893c` |
| Uji host | D9.4 lulus 23.409 kombinasi clamp. D9.5 memodelkan 255 mask CPU. Di perangkat, domain schedstat terbaca CLS `0f`/`70` dan MC `ff`; cache sysfs L2/L3 `0-7`. |
| Build gabungan | M3 memeriksa 522 modul dan 31.074 impor ber-CRC. Paket M4 memuat 502 modul. |
| Scheduler dan DVFS | Simbol dan layout `rq` cocok antara GKI dan modul. Pada build D9.6 di cloud, KCFI memeriksa 92 pasangan di M3 dan 90 di M4. Semua cocok. Ada 7 nama tanpa pasangan di M3 dan 2 di M4. |
| ABI lokal | **8/8 PASS** terhadap build `full` pada pin common aktif. Sebanyak 3.964 simbol diperiksa, 0 CRC berbeda dan 0 impor non-KMI di luar daftar izin. |
| Boot dan UI | D9.6 KernelSU lulus boot, scroll dan perpindahan aplikasi. Belum ada pengukuran perbandingan performa. |
| Policy dan governor | Di perangkat D9.6, policy 0/4/7 memakai `sugov_ext` dan `mtk-cpufreq-hw`; latensi transisi dan batas naik/turun `1000 µs`. Frekuensi merespons beban. |
| ABI resmi AOSP | **NOT RUN**. Pin ini belum menyediakan `gki/aarch64/abi.stg` resmi. |

### Image D9.6

Kandidat 17 Desember 2026 memuat lima commit device setelah [P4](#image-rujukan).
Pin common dan vendor sama. Akhiran rilis berubah dari `-dirty` ke `-rama982`.
Kedua image berukuran 64 MiB dan lulus pemeriksaan `SHA256SUMS`.

| Identitas D9.6 | Nilai |
|---|---|
| Rilis | `7.3.5-android18-0-g01edf3f5566f-rama982-4k` |
| Build ID | `7f84ce1630ee88fbd145969a85b7e2ffd9a9b9f2` |
| KernelSU SHA-256 | `4578a1a6393e81013cf1c8cbf7f10a6bb363fc744dcba2cc1bd434bae021ecbd` |
| Standar SHA-256 | `d7811172bb79dcf9d8cb63afb85537e9294da9416dcdef184bd60029be80eb6a` |
| KernelSU / standar MD5 | `792acd9482d3d3cfd3b49cb28f1b1e11` / `ce21175ac8d548b9a1ad60313bf3cc2a` |
| SHA-256 `candidate.stg` | `dabdd8e0f6f0da3b6aaf64bba8326643caee87ec466cd45b414beead205edfe2` |
| Uji perangkat | **KernelSU boot PASS 18 Desember 2026.** Scheduler, DVFS, scroll dan app switch lulus; varian standar belum diuji. |
| Reproduksi | Build independen M5.6 dan perbandingan langsung STG dengan P4 belum dilakukan. |

Uji perangkat KernelSU 18 Desember 2026 memakai `boot_a` yang cocok dengan
SHA-256 image KernelSU, `sys.boot_completed=1`, `vendor.all.modules.ready=1`
dan 504 modul. Tidak ada `Unknown symbol`, version magic, panic, BUG, thermal
trip atau lockup. UI: Settings 76 ms, 1014 frame dengan 1 janky (0.10%,
p99 27 ms), Chrome 281 ms; scroll dan recents lulus. Satu pengecualian
framework saat boot di `com.transsion.systemserver` tercatat di logcat.
Suspend/resume dan beban berulang belum diuji.

## Image rujukan

**P4 · KernelSU · boot PASS pada 17 Desember 2026.** SHA-256 `boot_a`
dan Build ID cocok. Varian standar belum diuji di perangkat.
Kedua image Single Boot memakai header v4 dan berukuran 64 MiB.

| Identitas P4 | Nilai |
|---|---|
| Sumber | common `01edf3f5566f` · device `8d6751cb875a` · vendor `1ae0e195893c` |
| Rilis | `7.3.5-android18-0-g01edf3f5566f-dirty-4k` |
| Build ID | `bdffb4c912c84a23ec9e24af4a7ffbce02f15edb` |
| KernelSU SHA-256 | `48aecb478d8cd8ac237ea1c2aa5533a5cf490da7361b57b09a92acdceacc9225` |
| Standar SHA-256 | `ced5221267b4df7c7eadf1c6f289660d5923aed099efc5b1b255be866d8b2d99` |
| KernelSU / standar MD5 | `70b33c98c5b535defee44a916e325da4` / `c19f9345843dc85b546f5545bffa4873` |
| ABI lokal | **8/8 PASS**, 0 CRC berbeda, 0 impor non-KMI di luar daftar yang diizinkan |
| Reproduksi | Build independen M5.6 belum dilakukan untuk P4 |

Nama berkas dipakai ulang. Identifikasi paket dengan SHA-256.
[Bukti P4 dan paket terdahulu](../archive/7.3/BUILD-HISTORY.md#image-rujukan)
mencakup dua build P0 yang berbeda untuk uji layar dan pengukuran waktu build.

## Status uji perangkat dan subsistem

Setiap baris menyebut versi yang benar-benar diuji. Hasil versi lama
tidak memastikan perilaku kandidat D9.

| Subsistem | Bukti terakhir | Batas verifikasi |
|---|---|---|
| Scheduler, PELT, Task Turbo, VIP | Boot dan UI D9.6 KernelSU lulus; policy 0/4/7 `sugov_ext`, frekuensi merespons beban, scroll dan app switch tanpa ANR | Perilaku runtime D9.1–D9.4 belum diukur terarah; belum ada pembanding performa |
| Panel dan video | P4 melalui siklus layar, kecerahan, transisi 60↔120 Hz dan rotasi YouTube tanpa timeout CMDQ, underflow OVL atau timeout fence | Kecerahan saat transisi 144 Hz dan pemeriksaan visual setelah layar menyala belum dicatat |
| Kamera | Pergantian mode dengan AI AF bawaan lulus pada D7.2 | Malam otomatis, Super Malam dan HDR setelah perubahan D7.3 belum dikonfirmasi |
| TWRP dan sentuhan | Sentuhan recovery lulus pada 7.3.1, sentuhan Android berfungsi pada 7.3.2 | Perlu uji ulang recovery pada LTS |
| Konektivitas | Wi-Fi tersambung di 7.3.2, data CCMNI tercatat pada D3 | Transfer, panggilan, IMS, Bluetooth dan GPS belum diuji menyeluruh |
| Sensor, audio, pengisian, NFC dan sidik jari | Perangkat terdeteksi pada 7.3.2 | Uji fungsi pada LTS masih terbuka |
| Mali, haptic, LED, Iris5, IncFS | [Bukti awal](../archive/7.3/BUILD-HISTORY.md#status-uji-perangkat--subsistem) | Belum ada verifikasi lengkap pada LTS |
| Stabilitas | Boot D9.6 KernelSU dengan uptime sekitar 8 jam; 0 panic, lockup, BUG atau thermal trip | Suspend/resume, deep sleep dan beban berulang masih terbuka |

## Ringkasan fase M0–M8

- **M0–M6.2 selesai** untuk bringup awal, termasuk boot Android 17.
- **M7 terbuka.** Prioritaskan [kontrol 165SP09](sp09/PLAN.md#sp092--bangun-kontrol-dan-periksa-boot-awal)
  dan tindak lanjut [regresi](TRACKER.md) saat muncul gejala. Pertahankan
  integrasi D9 sebagai acuan scheduler.
- **M8 terbuka.** Stabilitas dan [build independen seri final](BUILD.md#build-independen-m56)
  masih diperlukan. Rilis publik mengikuti [syarat promosi](PLAN.md#promosi-setelah-m8).

Lihat [indeks arsip 7.3](../README.md#arsip-73-archive73) untuk riwayat teknis.
