<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Memilih pemeriksaan 7.3

[Status kandidat](../STATUS.md) · [Identitas target](../firmware/165SP09/README.md) · [Kontrak ABI](../ABI.md)

Mulai dengan pemeriksaan yang sesuai perubahan. Simulasi host menguji
jalur yang dimodelkan. Untuk kandidat perangkat, ikuti [audit satu build](../BUILD.md#uji-lokal-dengan-satu-build)
dan [boot pada slot terverifikasi](boot.md). Gunakan uji fungsi terarah
ketika ada gejala.

| Perubahan atau gejala | Prosedur | Bukti yang dicari |
|---|---|---|
| Manifest, dokumentasi | Dari root manifest jalankan `python3 -B tools/check-doc-links.py` dan `python3 -B -m unittest discover -s tests` | Tautan dan indeks lengkap. Catat tes gagal atau dilewati. |
| Fork, seri patch, ABI | [Pin](../BUILD.md#seri-patch-dan-pembaruan-pin), [verifikasi M5](../BUILD.md#verifikasi-lokal-m54) | Sumber tepat, impor tercakup, `report.json` sesuai paket, delta STG ditinjau |
| Relink, pemulihan output | [Reuse GKI](../BUILD.md#uji-relink-dari-objek-m3) dan [cache](../BUILD.md#uji-cache-compiler-m3-ke-m4) | Hash paket, aturan invalidasi, ukuran dan pembanding |
| Init, firmware, VINTF | [Host dan recovery](boot.md#pemeriksaan-firmware-m61), [VINTF](boot.md#uji-host-vintf) | Urutan muat, deteksi input, PID stabil dan boot selesai |
| MT6375 atau sensor kamera | [Uji bersama](regression.md#uji-host-mt6375-dan-suhu-kamera) | Timer, kontrak PD dan pembacaan sensor dengan runtime PM |
| Kamera dan JPEG | [Teardown](../subsystems/camera.md#uji-host-teardown-jpeg) | Cleanup setelah probe gagal dan remove berulang |
| DRM, MML atau panel | [Uji silang](regression.md#layar-dan-daya) | Fence dan lock per CRTC, urutan doze dan kecerahan |
| GPUEB atau thermal | [Tabel limiter](../subsystems/gpu.md#gpu-001), [pembanding thermal](../subsystems/thermal.md#therm-001) | Sinkronisasi waktu, profil, clock saat aktif dan batas efektif |
| Scheduler dan Binder | [Simulasi UX](../subsystems/scheduler.md#simulasi-transsion-ux), [audit scheduler](../subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs) | Siklus tag dan VIP, seri hook, KCFI dan layout `rq` |
| Reclaim dan VFS | [Alokasi swap](../subsystems/memory.md#uji-host-tabel-swap), [NoMount](../NOMOUNT.md#uji-host-nomount) | Bandingkan allocator dan periksa prototipe VFS sebelum uji perangkat |
| Storage dan jaringan | [Cakupan M7](regression.md#penyimpanan-dan-konektivitas) | Model UFS, transfer, firmware radio dan koneksi |

## Lingkungan uji host

Gunakan Bash dan Python 3. Ikuti [sinkronisasi](../BUILD.md#sinkronisasi-pertama).
Mulai di `ws`, tetapkan `MANIFEST_ROOT` ke path absolut checkout manifest
dan gunakan direktori sementara profil. Di setiap shell siapkan variabel berikut.

```bash
profil="${MANIFEST_ROOT:?Tentukan root manifest}/experiment/7.3"
out=../out-7.3
lab="$out/lab"
work="$out/work"
audit="$out/audit"
export TMPDIR="$(dirname "$PWD")/tmp"
```

Jika hanya perlu sumber, jalankan `"$profil/build-kernelsu.sh" --prepare-only`
sekali untuk menyelaraskan lab `full`. Simulasi yang sudah menyertakan
langkah itu dapat dijalankan langsung. Audit modul memerlukan keluaran M3,
VINTF memerlukan work M4 dan ekspor memerlukan laporan M5 dari build yang
sama. Jangan mengambil direktori dari kandidat lain.

## Mencatat satu kandidat

Buat entri di [status](../STATUS.md#pin-aktif-dan-bukti-per-varian)
per kombinasi sumber dengan baris terpisah per varian. Pindahkan rekaman
yang tergantikan ke [riwayat](history.md) sambil mempertahankan tautan.

- Waktu UTC, manifest, tiga SHA, mode build, rilis dan Build ID.
- Nama ekspor, ukuran, SHA-256, MD5 dan lokasi bukti permanen.
- Kompilasi, audit statis, ABI lokal, pembanding STG dan ABI resmi secara terpisah.
- Model, ROM, asal bukti firmware, slot, boot, recovery, fungsi dan ID isu.

Tulis “belum diketahui” beserta bukti yang kurang. Jangan menyimpulkan
hasil varian lain dari satu log atau mengandalkan tautan CI sementara.
