<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Riwayat validasi X6871 7.3

[Kandidat aktif](../../STATUS.md) · [Keputusan repositori](../../PLAN.md) · [Arsip bringup](../../../archive/7.3/BRINGUP-PLAN.md)

- [Build dan boot](builds.md): paket, hash, audit dan log boot
- [Uji driver](drivers.md): uji host dan batas verifikasi per subsistem

Gunakan urutan pin, varian, slot dan hash untuk memilih pembanding.
Tiap rekaman memiliki cakupan sendiri. Pengujian build terdahulu tidak
meluluskan penggantian `common` atau modul di kemudian hari.

| Rekaman | Bagian |
|---|---|
| Build 7.3.11 | [Perbaikan CWB](builds.md#build-7311-dengan-perbaikan-cwb) |
| Build 7.3.6 | [Perbaikan driver](builds.md#build-736-dengan-perbaikan-driver), [sebelum rebase](builds.md#build-736-sebelum-rebase) |
| Build Kbuild 7.3.5 | [Tahap 3B](builds.md#build-lokal-kbuild-tahap-3b), [tahap 3A](builds.md#build-lokal-kbuild-tahap-3a), [tahap 1 dan 2](builds.md#build-lokal-kbuild-tahap-1-dan-2) |
| Build dan boot lain | [Droidspaces](builds.md#build-droidspaces), [SLUB](builds.md#build-slub-sebelum-perubahan-gpueb), [boot SLUB](builds.md#boot-pin-slub), [VINTF](builds.md#vintf-android-16-dan-17), [SP09.8](builds.md#build-tcpc-dan-trace-mml-sp098), [kontrol SP09.2](builds.md#kontrol-sp092), [tindak lanjut SP09](builds.md#tindak-lanjut-sp09-sebelum-integrasi) |
| Alur build | [Relink M3](builds.md#uji-relink-m3), [satu direktori output](builds.md#satu-direktori-output), [server sementara](builds.md#build-di-server-sementara) |
| Daya dan kamera | [TCPC SP09.3](drivers.md#tcpc-dan-pengisian-sp093), [JPEG SP09.5](drivers.md#jpeg-kamera-dan-flash-sp095), [MT6375 dan suhu](drivers.md#mt6375-dan-suhu-kamera) |
| Display | [DRM SP09.4](drivers.md#penantian-daya-drm-sp094), [present fence](drivers.md#present-fence-drm-v1), [panel](drivers.md#panel-rm69220), [mode awal](drivers.md#mode-awal-dan-dimming), [AOD](drivers.md#riwayat-aod) |
| GPU, scheduler dan boot | [SP09.6](drivers.md#gpu-thermal-dan-scheduler-sp096), [Transsion UX](drivers.md#transsion-ux), [SP09.7](drivers.md#boot-penyimpanan-dan-konektivitas-sp097) |
