<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Audio · X6871 7.3

[Indeks isu](../TRACKER.md) · [Status build](../validation/history/builds.md#build-headset-usb-c-analog)

X6871 memakai codec MT6368, dua amplifier speaker FS1599 dan port USB-C
untuk headset analog. Headset USB-C yang memiliki DAC sendiri memakai
jalur [USB Audio digital](#audio-003).

## Investigasi

### AUDIO-001

**Headset USB-C analog tidak terdeteksi** · Diterapkan

DTBO stock mengisi `tran_typec_type = <3>` pada `tran-audio-controller`,
yaitu saklar GPIO DIO32020 dan DIO1520. Modul stock
[165SP09](../firmware/165SP09/SOURCES.md) meneruskan kejadian Type-C ke
`mt6368-accdet` lalu mencari posisi mikrofon. Pada port, tiga bagian
jalur ini kosong atau tidak ada.

| Commit device | Perubahan |
|---|---|
| `bd418a1f6ce9` | `splitswitch-gpio` membaca kedua GPIO dari `tran-audio-controller` dan memindahkan D+/D- ke codec. |
| `baa401d7316a` | `mt6368-accdet` memilih kedua kontak SBU bergantian dan membaca tegangan mikrofon. Tanpa interupsi accdet dalam 200 ms, perangkat dilaporkan sebagai headphone. |
| `a6a91a7b8616` | Modul `tran_audio_typec` menerima `TYPEC_ATTACHED_AUDIO` dari port Type-C. |

Perbedaan yang disengaja dari stock:

- GPIO diminta sebagai keluaran. gpiolib 7.3 menolak penulisan ke pin
  yang masih berupa masukan, sedangkan stock hanya menulis nilainya.
- Probe `tran_audio_typec` ditunda sampai saklar dan TCPC siap. Stock
  hanya mencoba sekali.
- Hanya jalur saklar GPIO tipe 3 yang diport. Saklar I2C dan tipe 6 yang
  didukung modul stock tidak dipasang di X6871.

Kesimpulan [arsip 6.12](../../archive/6.12/PRETEST.md#modul-yang-bisa-dipangkas-tran_audio_typec)
bahwa `tran_audio_typec` tidak diperlukan tidak berlaku untuk 165SP09.

**Fungsi headset belum diuji.** Setelah ponsel menyala, colok headset
analog pada kedua arah lalu periksa pemutaran, mikrofon, tombol dan
kembalinya suara ke speaker saat dicabut. Pastikan pengisian dan data USB
tetap normal. Headset yang sudah terpasang sejak boot mungkin perlu
dicolok ulang karena TCPC tidak mengulang kejadian lama.

### AUDIO-002

**Bit daya DAC kiri tetap menyala setelah earpiece dimatikan** · Diterapkan

Jalur `Voice Playback` menyalakan bit 0 dan 3 pada `AUDDEC_ANA_CON0`,
tetapi pemadamannya membersihkan bit 0 dan 2. Commit device `ec1fa8f71e6c`
menyamakan mask menjadi `0x9` seperti stock. Dampak daya belum diukur.

### AUDIO-003

**Laju rekam dan pemulihan transfer kontrol USB Audio** · Diterapkan

Pada 165SP09, `xhci_mtk_init_snd_quirk` menetapkan batas bawah rekam
48 kHz untuk `2a70:1881`. Device `d7c7201f0ef6` menerapkan batas ini
pada tabel laju diskret. Jika semua laju tersaring, tabel asli tetap
dipakai. Batas bawah rekam dan putar dapat diatur terpisah.

Stock memeriksa durasi saat transfer kontrol dibatalkan. Device
`33a00846be79` dan `67bc5378786b` menyimpan waktu pengajuan di data
privat URB. Hanya pembatalan yang diterima pada ring aktif dengan
durasi lebih dari 3.000 ms penuh yang dapat menjadwalkan reset.
Penyelesaian normal tidak memicunya. Nilai `uac_ctrl_timeout_ms` nol
mematikan pemulihan.

Port membatasi pemulihan pada `SET_INTERFACE` dan `SET_CUR` dengan
nilai bukan nol yang ditujukan ke fungsi audio. Perangkat harus
terkonfigurasi dan terdaftar pada ALSA. USB core mengelola referensi
antarmuka dan pekerjaan reset. Reset memengaruhi seluruh perangkat
USB gabungan, termasuk fungsi lain di dalamnya.

Dari [lingkungan host](../validation/README.md#lingkungan-uji-host),
jalankan [uji PCM dan pemulihan](../../../experiment/7.3/tests/integration/check-usb-audio.py).

```bash
python3 -B "$profil/tests/integration/check-usb-audio.py" "$lab"
```

Lihat [hasil build](../STATUS.md#build-7311-dengan-usb-audio-dan-sbe).
Jika ada regresi, bandingkan daftar laju, rekam, putar, cabut-pasang
dan resume dengan DAC yang sama pada stock. Periksa apakah pembatalan
memicu reset berulang atau memutus fungsi lain pada perangkat gabungan.

## Perilaku yang sesuai stock

- DTB stock menonaktifkan `adspsys`. Pesan ADSP yang gagal boot atau
  `dsp_id not support` pada log bukan kerusakan.
- AFE, amplifier FS1599 dan jalur headphone MT6368 setara dengan modul
  stock berdasarkan perbandingan register dan fungsi.
