<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Profil mainline X6871

**Eksperimen Linux 7.4 di atas `android-mainline`.** Profil utama tetap
[7.3](../7.3/README.md). Status, batas uji dan asal patch ada di
[panduan mainline](../../docs/mainline/README.md).

```bash
./profiles/mainline/sync.sh ../x6871-mainline
cd ../x6871-mainline/ws
"$MANIFEST_ROOT/profiles/mainline/build.sh"
```

Output bawaan `../out-mainline`. Jangan memakai workspace atau output 7.3.

| Berkas | Isi |
|---|---|
| [`full.lock`](full.lock) | Pin fork kernel cabang `x6871-android-mainline` serta repo modul device dan vendor yang sama dengan 7.3 |
| [`profile.env`](profile.env) | Seri Linux dan nama rilis kernel |
| [`abi/x6871/`](abi/x6871/) | Daftar izin impor `vmlinux` yang ditinjau untuk profil ini |
| [`build.sh`](build.sh), [`sync.sh`](sync.sh) | Memanggil skrip 7.3 dengan `X6871_PROFILE` ke direktori ini |
| [`devices/x6871/`](devices/x6871/) | Daftar modul bersama tanpa `timer-mediatek.ko`, karena Linux 7.4 memiliki driver bawaannya |
| `toolchain.lock`, `firmware.env`, `patches`, `ramdisk` | Tautan ke [profil 7.3](../7.3/README.md#susunan-direktori) |
