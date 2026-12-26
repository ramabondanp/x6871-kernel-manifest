<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Sentuhan dan gestur · X6871 7.3

[Indeks isu](../TRACKER.md) · [Status build](../validation/history/builds.md#build-penyelarasan-sentuh)

X6871 memakai Goodix GT9916. `gt9916_common` berbicara dengan IC, sedangkan
`adaptive-ts` menyediakan node dan ioctl untuk userspace. Untuk sentuhan di
recovery, lihat [BOOT-002](../validation/boot.md#boot-002).

## Investigasi

### TOUCH-001

**Selisih driver sentuh terhadap modul stock 165SP09** · Diterapkan

`llvm-objdump` pada `adaptive-ts` dan `gt9916_common` dari
[165SP09](../firmware/165SP09/SOURCES.md) menunjukkan lima selisih yang
aktif di X6871. Setiap selisih diperbaiki dalam satu commit device.

| Commit device | Selisih sebelumnya dan perubahan |
|---|---|
| `1bb830e140db` | Sakelar ketuk ganda ikut mengatur ketuk sekali. Kini tiap jenis gestur mengikuti sakelarnya sendiri di `/proc/gesture_function`. FOD tetap memakai `/proc/fingerprint_status`. |
| `48a508531a9a` | Gestur huruf dan geser dibuang sebagai tidak didukung. Kini dilaporkan dengan tombol yang sama seperti ketuk ganda. Huruf juga memerlukan sakelar umum `al`, yang awalnya nonaktif seperti stock. |
| `5187e7c91dde` | Perintah `0xa6` selalu menyalakan semua gestur di IC. Kini membawa mask gestur yang nonaktif. |
| `4f43794ac2fa` | Mode charger tidak dikirim bila kabel terdeteksi sebelum inisialisasi selesai. Kini dikirim pada akhir inisialisasi. |
| `710387abf55c` | Mode saku diaktifkan di DT tetapi belum ada di driver. Tambahkan ioctl `0x0c`, `/proc/tp_large_area_mistouch_switch`, perintah IC `0x70` dan tombol 251. |

Selisih berikut sengaja dipertahankan.

- Bit ketuk sekali pada mask juga mencakup FOD. Bit itu hanya dimatikan
  bila ketuk sekali dan FOD sama-sama nonaktif.
- Tombol mode saku juga dilepas saat mode dimatikan. Mode dikirim ulang
  setelah IC di-reset saat bangun.
- Node `gesture_flag` tetap mengatur sakelar ketuk ganda seperti perilaku
  port sebelumnya. Di stock, nilainya menghentikan atau memulihkan gestur.
- `/proc/custom_mistouch` menulis pengaturan salah sentuh khusus ke GT9916.
  Port tidak menyediakannya karena pemakainya belum ditemukan. Tidak semua
  aplikasi 165SP09 sudah diperiksa.
- `/proc/tp_scene` dan `/proc/tp_micro_control_accuracy` tidak ditambahkan.
  Driver GT9916 stock tidak mengenali perintahnya.

Pada perangkat, matikan ketuk ganda lalu periksa ketuk sekali dan FOD saat
layar mati. Nyalakan kembali dan ulangi. Periksa gestur huruf dari
pengaturan, mode saku, sentuhan setelah bangun dan sentuhan saat boot
dengan charger terpasang.
