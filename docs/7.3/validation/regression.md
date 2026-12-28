<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Regresi lintas subsistem 7.3

[Pilih pemeriksaan](README.md) · [Bukti dan batas pengujian](../STATUS.md#status-uji-perangkat-dan-subsistem)

Ulangi gejala pada firmware yang sama. Simpan waktu, varian, slot, hash,
suhu awal dan kondisi pengisian agar hasil dua driver bisa dibandingkan.

## Layar dan daya

- Pada siklus OFF → DOZE → ON, korelasikan [trace fence](../subsystems/display.md#uji-present-fence-drm-v1)
  dengan [PM dan MML](../subsystems/display.md#uji-host-penantian-daya-drm-v1)
  dan [level panel](../subsystems/display.md#uji-host-panel-rm69220).
- Saat mengisi daya, pisahkan [pergeseran gambar](../subsystems/display.md#disp-005)
  dari [kegagalan suspend TCPC](../subsystems/charging.md#chg-001).
  Periksa `device_prepare` sebelum menyimpulkan ada timeout DRM.
- Untuk jank saat panas, bandingkan waktu frame dengan [limit efektif](../subsystems/thermal.md#therm-001)
  dan [frekuensi CPU](../subsystems/scheduler.md#sched-002).

## VideoGo dan codec

### VGO-001

**Video laju tinggi bisa masuk mode hemat daya** · Diterapkan

Decoder dan encoder MediaTek mengirim laju adaptif ke VideoGo melalui
`mtk_vcodec_send_info_to_vgo`. Mode hemat daya mensyaratkan satu atau
dua decoder dalam rentang target dan tanpa encoder. Pada 165SP09,
`videogo.ko` menerima 1–60 fps saat sesi dibuka. Sesudah pembaruan,
modul stock menguji `100 × laju ≤ 7200` dengan perbandingan tak bertanda.
Rumus lama di 7.3 menerima hingga 1.440 fps sehingga 90 dan 120 fps
juga lolos.

Device `8339af0b2a9f` membatasi laju adaptif ke 0–72 fps. Nilai nol
hanya diterima setelah pembaruan. Driver menyimpan keputusan tiap sesi
agar pembaruan satu decoder tidak mengubah status decoder lain yang
belum melaporkan laju. Saat sesi berakhir, hanya sesi yang terhitung
yang mengurangi penghitung. Lihat [hasil per kandidat](../STATUS.md#build-7311-dengan-ambang-videogo).

Dari [lingkungan uji host](README.md#lingkungan-uji-host), jalankan
[uji VideoGo](../../../profiles/7.3/tests/integration/check-videogo.py)
dengan lab `full` yang sesuai.

```bash
HOSTCC=gcc python3 -B "$profil/tests/integration/check-videogo.py" "$lab"
HOSTCC=clang python3 -B "$profil/tests/integration/check-videogo.py" "$lab"
```

Uji mengambil fungsi pengolah event dan syarat mode hemat daya dari
sumber driver. Simulasi satu worker mencakup penutupan sebelum pengukuran,
decoder campuran, decoder ketiga dan encoder. Uji ini tidak mengukur
daya atau memodelkan penjadwalan worker.

Pada perangkat, bandingkan stock dan kandidat dengan video 30, 60, 90
dan 120 fps. Catat laju yang dilaporkan codec, perubahan mode, frame
yang terlewat dan pemulihan setelah sesi ditutup. Ulangi dengan dua
decoder dan saat merekam. Tinjau kembali patch bila keputusan pada
laju terukur yang sama menyimpang dari stock.

Loom tetap terpisah. Init PowerHAL stock mengatur izin parameter
`/sys/module/videogo/parameters/mtk_vgo_sc_vp_lp_loom`. Periksa nilainya
saat idle, pemutaran dan setelah berhenti pada stock. Telusuri event
`VGO_RECV_STATE_OPEN` di kedua modul bila ada bukti Loom diaktifkan.
Payload stock 20 byte dan pasangan codec–VideoGo 7.3 memakai 12 byte.

## Penyimpanan dan konektivitas

Periksa [keputusan modul](../firmware/165SP09/MODULES.md#keputusan-integrasi-sp097)
dan [hasil SP09.7](history/drivers.md#boot-penyimpanan-dan-konektivitas-sp097).
Catat model UFS dan PM QoS, konfirmasi firmware SOC7, lalu bandingkan
transfer Wi-Fi dan Bluetooth sebelum dan sesudah suspend. Bedakan modul
termuat dari koneksi dan transfer yang berhasil.

Untuk [DPMAIF](../subsystems/connectivity.md#md-001), jalankan dari
workspace dengan lab profil `full`.

```bash
for cc in gcc clang; do
    HOSTCC=$cc python3 -B "$profil/tests/integration/check-dpmaif.py" "$lab"
done
```

Uji menjalankan tabel v5, pemilihan tingkat kecepatan dan pengiriman
permintaan DRAM dari sumber lab. Penyedia OPP dan interconnect
disimulasikan. Periksa ambang naik dan turun, penjumlahan antrean,
downlink, pelepasan permintaan, kegagalan lookup jalur dan penolakan ICC.

## MT6375 dan suhu kamera

[Alarm dan suspend](../subsystems/charging.md#chg-001) dan [sensor kamera](../subsystems/camera.md#cam-001) berbagi harness. Catat hasilnya secara terpisah.

## Uji host MT6375 dan suhu kamera

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](README.md#lingkungan-uji-host).

Setelah menyiapkan lab `full`, jalankan
[uji callback](../../../profiles/7.3/tests/integration/check-tcpc-camera.py)
dari workspace Repo.

```bash
python3 -B "$profil/tests/integration/check-tcpc-camera.py" "$lab"
```

Skrip memerlukan Python 3 dan `HOSTCC` (bawaan `cc`). Uji ini mengambil
fungsi TCPC dan V4L2 dari lab dan menyimulasikan alarm, I²C dan runtime PM.
Untuk [attach sink](../subsystems/charging.md#chg-002), pengujian
menjalankan callback deteksi asli dengan status charger dan adaptor
simulasi. Periksa charger yang terlambat, kegagalan baca, batas 20 dan
40 pemeriksaan, pergantian peran serta cabut-pasang saat tick tertunda.
Uji memakai tabel SP09 berisi 56 timer. ID timer pada port dapat berbeda.
Lihat [batas uji](history/drivers.md#mt6375-dan-suhu-kamera) serta
[perbandingan dengan callback stock](../firmware/165SP09/SOURCES.md#audit-acuan-uji-host).

Uji kontrak PD dan pembersihan TCPC memakai lab yang sama:

```bash
python3 -B "$profil/tests/charging/check-tcpc-lifecycle.py" "$lab"
python3 -B "$profil/tests/charging/check-mtu3-pd.py" "$lab"
```

Skrip pertama memeriksa `explicit_contract`, cleanup `tcpc_device_unregister`
yang idempoten dan pelepasan port parsial `rt_pd_manager`. Skrip kedua
memerlukan header Linux UAPI dan pthread. Ia menjalankan fungsi pengiriman
EP0 pada FIFO simulasi, memeriksa isi permintaan asli dan menguji pembacaan
kontrak saat MT6375 dilepas. Ulangi dengan `HOSTCC=gcc` dan `HOSTCC=clang`.
Lihat [uji USB pada perangkat](../subsystems/charging.md#respons-konfigurasi-usb-saat-kontrak-pd-aktif).

## Peringatan lintas driver

### WQ-001

**Peringatan workqueue** · Dipantau

Perbaikan sudah masuk kedua repo modul. Cek ulang flag lokalitas di `sensorhub` dan pemakaian antrean lama di `trace_mmstat` bila ada WARNING.

Bukti terdahulu — [Audit workqueue](../../archive/7.3/TRACKER-HISTORY.md#3-isu-audit-modul--reproduksi).

### PM-001

**Daya dan alokasi saat probe kamera** · Dipantau

Pisahkan peringatan `mtk-scpsys`, clk dan regulator saat probe kamera dari kegagalan alokasi. Catat proses, order, waktu dan dampak.

Bukti terdahulu — [Boot D4](../../archive/7.3/TRACKER-HISTORY.md#312-warning-boot-d4-mtk-scpsysclkregulator-dan-alokasi-sbe).

### PM-002

**SoC tidak mencapai tidur dalam saat suspend** · Diterapkan (bukti host)

- **Gejala:** `26M_off_pct` selalu 0 dan `univpll` serta `mmpll` tetap menyala.
- **Penyebab:** `mtk-scpsys` menyalakan domain daya saat boot. Kernel
  menahannya tetap menyala sampai semua perangkat di DT punya driver.
  Syarat itu tidak terpenuhi di X6871.
- **Perbaikan:** `init_scp()` memasang `GENPD_FLAG_NO_STAY_ON`.
- **Bukti host:** [`check-genpd-idle.py`](../../../profiles/7.3/tests/power/check-genpd-idle.py)
  menunjukkan domain tetap menyala tanpa flag dan mati dengan flag.
- **Bukti perangkat:** tidur dalam baru tercapai di [Linux 7.4](../../mainline/README.md#suspend).
- **Belum diuji:** suspend 7.3 saat jaringan diam, layar mati dan menyala,
  video, kamera, audio dan telepon.

**Suspend 7.3 dengan Wi-Fi dan data modem aktif.** Paket 28 Desember 2026
pukul 09.05 WIB mencoba suspend 28 kali dalam 108 detik waktu kernel.

| Pengamatan | Hasil |
|---|---|
| Tidur yang tercatat SPM | 9 kali, total 2,0 detik |
| Pembangun | `wlan0` 7 kali, `DPMAIF_AP_RX0` 2 kali |
| Tanpa tidur SPM | 19 kali. 16 di antaranya tertahan wakelock Wi-Fi atau `dpmaif_wakelock`. |
| `26M_off_pct` | 0. Konektivitas meminta 26M di semua siklus (`CONN_SRCCLKENA`). |
| `debug_flag` | `0x110000fc` pada 6 siklus, jadi bagian infra dan DRAM sudah tidur |
| Peringatan `pll: … not closed` | 0 |

```text
[  226.315830] PM: PM: Pending Wakeup Sources: WLAN timeout dpmaif_wakelock
[  247.587992] Resume caused by IRQ 513, wlan0
```

Pengguna mengonfirmasi hotspot menyala, jadi bangun beruntun ini wajar dan
sama dengan pola [7.4 saat hotspot menyala](../../mainline/README.md#suspend).
Penyelidikan ditutup atas keputusan pengguna. Suspend 7.3 saat jaringan
diam tetap **NOT RUN**. Buka kembali bila baterai boros saat layar mati.
