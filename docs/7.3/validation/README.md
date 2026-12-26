<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Memilih pemeriksaan 7.3

[Status kandidat](../STATUS.md) · [Identitas target](../firmware/165SP09/README.md) · [Kontrak ABI](../ABI.md)

Mulai dengan pemeriksaan yang sesuai perubahan. Simulasi host menguji
jalur yang dimodelkan. Untuk kandidat perangkat, ikuti [audit satu build](../build/README.md#uji-lokal-dengan-satu-build)
dan [boot pada slot terverifikasi](boot.md). Gunakan uji fungsi terarah
ketika ada gejala.

| Perubahan atau gejala | Prosedur | Bukti yang dicari |
|---|---|---|
| Manifest, dokumentasi | Dari root manifest jalankan `python3 -B tools/check-doc-links.py` dan `python3 -B tools/run-tests.py` | Tautan dan indeks lengkap. Catat tes gagal atau dilewati. |
| Fork, seri patch, ABI | [Pin](../build/manual.md#seri-patch-dan-pembaruan-pin), [verifikasi M5](../build/audit.md#verifikasi-lokal-m54) | Sumber tepat, impor tercakup, `report.json` sesuai paket, delta STG ditinjau |
| UAPI dan kesetaraan fitur | [Audit fitur dan UAPI](../build/audit.md#audit-fitur-dan-uapi) | JSON selisih, perintah/flag/daftar muat cocok; batas statis dicatat |
| Relink, pemulihan output | [Reuse GKI](../build/manual.md#uji-relink-dari-objek-m3) dan [cache](../build/manual.md#uji-cache-compiler-m3-ke-m4) | Hash paket, aturan invalidasi, ukuran dan pembanding |
| Init, firmware, VINTF | [Host dan recovery](boot.md#pemeriksaan-firmware-m61), [VINTF](boot.md#uji-host-vintf) | Urutan muat, deteksi input, PID stabil dan boot selesai |
| MT6375 atau sensor kamera | [Uji bersama](regression.md#uji-host-mt6375-dan-suhu-kamera) | Timer, kontrak PD dan pembacaan sensor dengan runtime PM |
| Audio USB digital | [AUDIO-003](../subsystems/audio.md#audio-003) | Daftar laju ALSA, tujuan permintaan dan pembatalan transfer |
| Beban saat scroll | [SCHED-003](../subsystems/scheduler.md#sched-003) | Ambang SBE per laju layar dan pelepasan permintaan CPU |
| VideoGo dan codec | [Uji laju adaptif](regression.md#vgo-001) | Ambang awal dan setelah pembaruan, hitungan decoder saat sesi ditutup |
| Kamera dan JPEG | [Teardown](../subsystems/camera.md#uji-host-teardown-jpeg) | Cleanup setelah probe gagal dan remove berulang |
| DRM, MML atau panel | [Uji silang](regression.md#layar-dan-daya) | Fence dan lock per CRTC, urutan doze dan kecerahan |
| GPUEB atau thermal | [Tabel limiter](../subsystems/gpu.md#gpu-001), [pembanding thermal](../subsystems/thermal.md#therm-001) | Sinkronisasi waktu, profil, clock saat aktif dan batas efektif |
| Scheduler dan Binder | [Simulasi UX](../subsystems/scheduler.md#simulasi-transsion-ux), [audit scheduler](../subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs) | Siklus tag dan VIP, seri hook, KCFI dan layout `rq` |
| Reclaim dan VFS | [Alokasi swap](../subsystems/memory.md#uji-host-tabel-swap), [NoMount](../subsystems/nomount.md#uji-host-nomount) | Bandingkan allocator, periksa prototipe VFS dan jalankan aturan NoMount di VM sebelum uji perangkat |
| Storage dan jaringan | [Cakupan M7](regression.md#penyimpanan-dan-konektivitas) | Model UFS, transfer, firmware radio dan koneksi |

## Lingkungan uji host

Gunakan Bash dan Python 3.10+ dari [workspace tersinkronisasi](../build/manual.md#sinkronisasi-pertama).
Di `ws`, tetapkan `MANIFEST_ROOT` ke path absolut checkout manifest.

```bash
profil="${MANIFEST_ROOT:?Tentukan root manifest}/experiment/7.3"
export TMPDIR="$(dirname "$PWD")/tmp"
export REPO_CONFIG_DIR="$(dirname "$PWD")/config"
```

Daftar skrip simulasi host per subsistem beserta input utamanya ada di
[indeks simulasi 7.3](../../../experiment/7.3/tests/README.md).

Untuk [alur manual](../build/manual.md#integrasi-m35), pertahankan `lab`, `work`
dan jalur laporan yang dipakai saat build. Lewati blok berikut.
Untuk [mode satu output](../build/README.md#iterasi-single-boot-kernelsu-73),
pastikan `out` menunjuk direktori yang dipilih. Jika kosong, blok ini
memakai lokasi bawaan.

```bash
out="${out:-../out-7.3}"
lab="$out/lab"
work="$out/work"
audit="$out/audit"
```

**Memeriksa kandidat yang sudah dibangun.** Gunakan langsung direktori
dari build itu. Audit modul memerlukan keluaran M3, VINTF
memerlukan work M4 dan ekspor memerlukan laporan M5 dari build yang sama.
Jangan menyegarkan sumber di tengah pemeriksaan kandidat.

### Menyiapkan sumber untuk simulasi

Lewati langkah ini bila lab `full` sudah sesuai pin dan konfigurasi.
Jika perlu menyelaraskan sumber, **[ekspor image](../build/ci.md#ekspor-image-boot) yang ingin disimpan dan
salin laporan audit ke luar output lebih dahulu**. Walaupun tidak
mengompilasi kernel, `--prepare-only` dapat menghapus `audit/` saat pin
modul berubah. Perubahan mode reuse juga dapat menghapus `work/` beserta
image, dan perubahan konfigurasi dapat mengganti `lab/`.
[Pengelola output](../../../experiment/7.3/tools/build/output.py) hanya
menyimpan pembanding STG yang sudah diverifikasi.

Untuk mode satu output bawaan, jalankan sekali dari `ws`. Sertakan opsi
yang sama bila sebelumnya memakai `--no-reuse-gki` atau `--ccache`.

```bash
"$profil/build-kernelsu.sh" --prepare-only "$out"
```

Setelah pergantian pin, jalankan [build lengkap](../build/README.md#iterasi-single-boot-kernelsu-73)
sebelum menilai paket. Jangan memasangkan hasil lama dengan lab baru.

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
