<!-- SPDX-License-Identifier: GPL-2.0-only -->

# GPU dan GPUEB · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../validation/history/drivers.md#gpu-thermal-dan-scheduler-sp096)

PowerHAL meminta batas melalui GED dan GPUFreq. Pada MT6895 dengan
`DualBuck`, target bawaan adalah STACK. Wrapper meneruskan `CMD_SET_LIMIT`
ke GPUEB. Bandingkan [modul stock](../firmware/165SP09/MODULES.md#gpu-cpu-dan-kebijakan-thermal)
dengan [kebijakan thermal](thermal.md#therm-001) pada firmware yang sama.

## Investigasi

### GPU-001

**Offset tabel limiter dan frekuensi rata-rata STACK** · Diterapkan

| Area | Temuan | Keputusan |
|---|---|---|
| GPUEB MT6895 | Firmware SP09 menulis tabel limiter di `0x2be4`. Driver lama membacanya di `0x1ec4`. | Pertahankan ruang `0xd20` setelah tabel OPP sampai layout dasar cocok. Periksa `limit_table` dan clock aktual tanpa batas manual. |

[Perubahan device 84a61e72529f](https://github.com/ramabondanp/alps-kernel_device_modules/commit/84a61e72529f6c0a63442dcedcdf9c90240ea7cf)
memakai `CONFIG_MTK_GPUFREQ_TRAN_MT6895_ABI` dan menetapkan
`prbc_info.avg_freq` di `0x33c8`. Cocokkan pin modul yang dikemas.
Pada perangkat 165SP09 dengan akses root, jalankan perintah ADB berikut
saat diam lalu ulangi saat aplikasi aktif. Dua pembacaan `uptime`
membatasi waktu pengambilan sampel. Isi kedua node dapat berubah di
antara pembacaan.

```bash
adb shell "su -c 'cat /proc/uptime /proc/gpufreqv2/limit_table /proc/gpufreqv2/gpufreq_status /proc/uptime'"
```

1. Periksa 14 entri, prioritas dan indeks PPM. Cocokkan batas yang
   aktif dengan `PPM Ceiling` dan `PPM Floor`.
2. Untuk [frekuensi rata-rata STACK](https://github.com/ramabondanp/alps-kernel_device_modules/blob/84a61e72529f6c0a63442dcedcdf9c90240ea7cf/drivers/gpu/mediatek/gpufreq/v2/gpufreq_v2.c#L414-L429),
   baca nilai ketiga `Freq_HBVC/PRBC/AVG` pada [baris PRBC](https://github.com/ramabondanp/alps-kernel_device_modules/blob/84a61e72529f6c0a63442dcedcdf9c90240ea7cf/drivers/gpu/mediatek/gpufreq/v2/gpufreq_debug.c#L247-L251).
   Nilai itu berasal dari `prbc_info.avg_freq`.
3. Catat `PowerCount`, `DVFSState` dan `FmeterFreq` GPU serta STACK
   secara terpisah. Saat daya mati, indeks OPP terakhir tidak mengukur
   clock aktif.

Konfirmasi kedua bidang memori pada paket beridentitas lengkap sebelum
menutup pemeriksaan layout.

### GPU-002

**Respons -1 saat PowerHAL meminta boost** · Dipantau

**Batas tetap tersimpan. Hanya penerapan seketika yang tidak tersedia di
MT6895.** Driver AP stock SP09 memiliki keterbatasan yang sama, jadi pesan ini
bukan regresi port dan tidak perlu patch.

Pada rekaman terpisah dari audit paket, permintaan manual dan boost
SystemUI sama-sama perlu diperiksa. Cuplikan pertama berasal dari uji
batas manual. Dua baris berikutnya berasal dari sesi boost lain.

```text
[ 2713.235331] [GPU/FREQ][ERROR]`gpufreq_set_limit: fail to set STACK limiter: 12, ceiling_info: 28, floor_info: -3 (-1)
12-22 10:36:46.107  1500  1565 I libPowerHal: [setGPUFreq] final min/max = (0, 0)
[   47.466425] [GPU/FREQ][ERROR]`gpufreq_set_limit: fail to set STACK limiter: 12, ceiling_info: -3, floor_info: 0 (-1)
```

Di [header GPUFreq](https://github.com/ramabondanp/alps-kernel_device_modules/blob/84a61e72529f6c0a63442dcedcdf9c90240ea7cf/drivers/gpu/mediatek/gpufreq/v2/include/gpufreq_v2.h),
12 berarti `LIMIT_POWERHAL`, 4 dan 5 adalah limiter thermal, serta -3
mempertahankan sisi batas yang lain. Perbaikan layout tidak mengubah
format IPI atau nilai balikan.

Urutan di [firmware referensi SP09](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/firmware/gpueb.img),
kode RV33_A (offset berkas 512, panjang 126.672 byte):

| Langkah | Alamat | Hasil |
|---|---|---|
| `gpuppm_set_limit` menulis batas atas dan bawah | `0x8222`, tulis di `0x8356` dan `0x8378` | Tabel limiter berubah |
| Batas aktif dihitung ulang dan disalin ke memori bersama | `0x83d8`, `0x84c0` | Status dapat dibaca kernel |
| OPP saat ini dibandingkan dengan batas aktif | `0x850c` | 0 jika OPP tidak perlu berubah |
| OPP GPU dan STACK diterapkan bersama | `0x8552` ke `0xae24` | Selalu -1 |

Fungsi di `0xae24` hanya berisi `li a0, -1` dan `ret`. Padanannya di
driver, `__gpufreq_generic_commit_dual()`, juga kosong untuk MT6895. Pada
`mtk_gpufreq_mt6895.ko` stock SP09 fungsi itu hanya mengembalikan -22.
Nilai -1 menunjukkan bahwa respons berasal dari GPUEB.

Perubahan OPP berikutnya melewati `gpuppm_limited_commit`, yang membatasi
target dengan nilai tersimpan. Boost dan batas baru berlaku saat itu.

Logcat dan log kernel pada boot 7.3.11 cocok dengan urutan ini. Permintaan
pertama memaksa OPP 0 dan menghasilkan dua pesan. Pelepasannya 0,5 detik
kemudian tidak membutuhkan OPP baru dan tidak menghasilkan pesan.

```text
12-25 06:07:39.079  1511  1577 I libPowerHal: [setGPUFreq] final min/max = (0, 0)
[   35.939613] [GPU/FREQ][ERROR]@gpufreq_set_limit: fail to set STACK limiter: 12, ceiling_info: -3, floor_info: 0 (-1)
[   35.939750] [GPU/FREQ][ERROR]@gpufreq_set_limit: fail to set STACK limiter: 12, ceiling_info: 0, floor_info: -3 (-1)
12-25 06:07:39.597  1511  1577 I libPowerHal: [setGPUFreq] final min/max = (41, 0)
```

Firmware GPUEB pada perangkat uji belum dicocokkan dengan dump SP09.
Pertahankan pesan error karena jalur yang sama juga melaporkan kegagalan
IPI. Buka kembali jika nilai balikan bukan -1, atau jika `limit_table`
tidak memuat batas PowerHAL selama boost. Tutup setelah tabel itu
diperiksa di perangkat.

### GPU-003

**Mali CSF dan pelacakan memori** · Dipantau

| Area | Temuan | Keputusan |
|---|---|---|
| Mali Avalon `a16w` | `kbase_mmu_sync_pgd_cpu` ada di source; migrasi halaman sengaja dimatikan untuk kernel ≥6.18; CSF port lebih baru; hook telemetri `tranmem`/GED tidak punya konsumen terbukti | Pertahankan source; verifikasi `mali_csffw.bin` SP09 dan log `ged`/fault |
| `mtk_heap_debug` | Stock SP09 menghapus kprobe proses/FD yang ada di SP20; port memuat kprobe dan kedua penanda EGL untuk memtrack | Pertahankan; verifikasi registrasi kprobe dan output `/proc` di perangkat |

Saat ada fault, cocokkan versi DDK dan firmware, proses pemicu dan
registrasi memtrack. Buka kembali adaptasi telemetri bila ditemukan
konsumen aktif yang kehilangan data.

### GPU-004

**Perbaikan Mali CSF dari ARM r56p0** · Diterapkan (bukti host)

Driver aktif `a16w` berasal dari r54p1-11eac0. Perbaikan berikut dibuat
dengan acuan driver kernel ARM r56p0-18eac0. Jalur `clear_faults` dan
pelepasan dma-buf juga ditemukan di `mali_kbase_mt6895_a16w.ko` stock.

| Commit vendor | Masalah | Perbaikan |
|---|---|---|
| `b6219f3400a5` | `QUEUE_GROUP_CLEAR_FAULTS` menulis ke pointer NULL bila alamat GPU bukan milik antrean | Lewati region tanpa antrean |
| `3ce4878b9fbd` | Fence KCPU dan metadatanya dibebaskan tanpa jeda RCU | Bebaskan lewat `call_rcu()` dan tunggu callback sebelum device dilepas |
| `be1ae9fddd86` | Impor dma-buf yang gagal melepas attachment dan referensi dua kali. Kegagalan flag membaca konteks NULL. | Serahkan pelepasan ke alokasi setelah kepemilikannya berpindah |
| `6638e57862bc` | Status tunggu antrean memakai `SB_MASK` yang dapat tidak terdefinisi | Gunakan `CS_STATUS_BLOCKED_REASON` |
| `6631ba9b8258` | Halaman kotor tidak disinkronkan bila pelepasannya ditunda saat mode terlindungi | Sinkronkan sebelum menunda |
| `3e23a825dc98` | Nomor fd tetap terpakai bila salinan fence ke userspace gagal | Kembalikan dengan `put_unused_fd()` |
| `da143ecde716` | Kerja tock beruntun menahan kunci scheduler | Batasi empat aksi per penguncian |

Fence memakai `rcu_head` bawaannya. Versi ARM mengalokasikan memori saat
melepas fence dan membaca fence setelah menyerahkannya ke RCU bila alokasi
itu gagal.

**Uji host.** [`check-mali.py`](../../../profiles/7.3/tests/gpu/check-mali.py)
menjalankan fungsi asli dengan ASan dan UBSan. Register, DMA dan RCU
disimulasikan. Pada vendor `3e532cfb8ee7`, 8 dari 11 kasus gagal. Setelah
perbaikan semuanya lulus. Dari `ws`:

```bash
python3 -B "$MANIFEST_ROOT/profiles/7.3/tests/gpu/check-mali.py" vendor/mediatek/kernel_modules
```

Delapan objek terdampak dikompilasi untuk 7.3 dan 7.4 tanpa peringatan
baru. Impor baru `call_rcu`, `rcu_barrier` dan `put_unused_fd` tercantum
di allowlist kedua profil.

**Di perangkat.** [Paket 7.4 pukul 09.12 WIB](../../mainline/README.md#status)
boot normal dan kamera berfungsi tanpa fault Mali di log yang tersisa. Ini
menunjukkan tidak ada regresi pada kedua jalur itu. Jalur error yang
diperbaiki tidak terbukti terpicu di HP.

**NOT RUN.** Game, video terlindungi, frame gen dan build 7.3. Dampak batas
tock pada waktu frame belum diukur.

**Yang tidak diambil**

- Driver r56p0 utuh. Driver itu hanya menerima format firmware 0.4,
  sedangkan `a16w` yang memuat firmware SP09 hanya menerima 0.3. Arsipnya
  juga tidak memuat integrasi MT6895.
- `KRAKEHW_2348`. Workaround ini menyetel bit 1 `SHADER_CONFIG`
  (`SC_DISABLE_CRC_AFBC_COMPRESSED`). ARM memasangnya untuk Mali-G610, tetapi
  DT, driver stock dan driver `a16w` tidak. Nilai awal register dan biaya
  bandwidth belum diketahui. Baca `/sys/kernel/debug/mali0/quirks_sc`
  bila ada laporan kotak gambar lama atau rusak.
