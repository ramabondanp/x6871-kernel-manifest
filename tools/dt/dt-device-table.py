#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Susun tabel Markdown dari node DT, alias modul serta indeks sumber.

Gunakan --src-dir dan --stock-dir untuk menunjuk direktori yang dipakai
dt-compat-map.py. Setiap opsi boleh diulang untuk beberapa partisi.
"""

import argparse
from collections import Counter
import os
from pathlib import Path
import re

GROUPS = [
    ("Storage / UFS / MMC", r"ufs|scsi|cqhci|msdc|mmc|sdhci"),
    ("USB / Type-C / Charging", r"usb|typec|tcpc|charger|chg|battery|gauge|extcon|mtu3|xhci|otg|rfc|pd-|ucsi|mux|switch|^tc,|/tc_|tran_ldo|hl7139|tfcp|pca_|ambient_detect|temp_forecast"),
    ("Display / Touch / LED", r"disp|drm|dsi|mipi_tx|panel|lcm|backlight|led|pwm|touch|gt9|hx83|ft3|ili|focal|pixelworks"),
    ("Kamera / Flash", r"cam|imgsensor|eeprom|vcm|af-|flash|imgsys|seninf|camsv|mraw|dip"),
    ("Audio", r"audio|sound|snd|codec|amp|accdet|headset|jack|dmic|i2s|fs15|aw87|aw88|spk|vow|adsp|fsm|tfa"),
    ("Connectivity (WiFi/BT/GPS/NFC/FM)", r"wifi|wlan|bluetooth|bt-|conn|gps|gnss|nfc|pn5|fm-|wmt|consys|epda|hbt|fmradio"),
    ("Sensor (IMU/ALSPS/MAG/BARO)", r"sensor|accel|gyro|alsps|mag-|baro|msensor|sc7|bmi|icm|ak0|akm|stk|tcs|epl|ltr|cm36|sensorhub"),
    ("Fingerprint / Secure / TrustZone", r"fp|fingerprint|tz|tee|tui|sec-|gz|trusty|keymaster|smmu|iommu|svp|mtee"),
    ("PMIC / Regulator / Thermal", r"pmic|regulator|mt63|mt66|thermal|cooling|auxadc|rt5|ldo|buck|vcore|fan"),
    ("Power / PM / Clock / Debug", r"power|pm-|cpufreq|clk|clock|debug|aee|sram|nvmem|efuse|rproc|scp|mcupm|sspm|mali|gpu"),
    ("Modem / Jaringan seluler", r"md|modem|ccci|mddp|dpmaif|ccif|smd|sim|rpc"),
]

BAD_MOD_NAMES = {"ddk_kconfigs", "ddk_makefile", "srcs", "hdrs"}


def read_tsv(path):
    with open(path, errors="replace") as fh:
        return [line.rstrip("\n").split("\t") for line in fh if line.strip()]


def norm_alias(comp):
    return comp[:-2] if comp.endswith("C*") else comp


def canon(comp):
    """Samakan bentuk DT <-> alias modul: spasi/'-' jadi '_' (aturan modalias)."""
    return re.sub(r"[\s\-/]", "_", comp.strip()).lower()


def module_dirs(src_dirs, stock_dirs):
    if not src_dirs and not stock_dirs:
        # Compatibility with the original unpacked ramdisk/DLKM layout.
        version = os.environ.get("KERNEL_VER")
        if not version or Path(version).name != version or version == "..":
            raise ValueError("berikan --src-dir atau KERNEL_VER untuk tata letak lama")
        tmp = Path(os.environ.get("TMPDIR", "~/tmp")).expanduser()
        src_dirs = [tmp / "twrp-src/lib/modules" / version]
        stock_dirs = [tmp / "twrp-set2/lib/modules" / version]
        for part in ("vendor_dlkm", "odm_dlkm"):
            src_dirs.append(tmp / "dlkm-src" / part / "lib/modules" / version)
            stock_dirs.append(tmp / "stock-dlkm" / part / "lib/modules")
        src_dirs = [d for d in src_dirs if d.is_dir()]
        stock_dirs = [d for d in stock_dirs if d.is_dir()]
    if not src_dirs:
        raise ValueError("direktori modul hasil build tidak ditemukan, periksa --src-dir")
    src = {d.resolve(strict=True) for d in src_dirs}
    stock = {d.resolve(strict=True) for d in stock_dirs}
    for a in src:
        for b in stock:
            if a.is_relative_to(b) or b.is_relative_to(a):
                raise ValueError(f"direktori build dan stock tumpang tindih: {a}, {b}")
    return src, stock


def load_maps(path, src_dirs, stock_dirs):
    """Use the actual input roots, never a string prefix such as modules-old."""
    src, stock = {}, {}
    by_root = {d: src for d in src_dirs}
    by_root.update({d: stock for d in stock_dirs})
    roots = {}
    for number, parts in enumerate(read_tsv(path), 1):
        if len(parts) != 3:
            raise ValueError(f"{path}:{number}: perlu compatible, modul dan direktori")
        comp, name, directory = parts
        if directory not in roots:
            root = Path(directory).resolve()
            if root not in by_root:
                raise ValueError(f"{path}:{number}: direktori di luar pilihan: {directory}")
            roots[directory] = by_root[root]
        roots[directory].setdefault(canon(norm_alias(comp)), set()).add(name)
    return src, stock


def load_src(path):
    """compat-src.txt berisi "berkas:compatible" (grep -Ho)."""
    m = {}
    with open(path, errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line:
                continue
            if "\t" in line:
                f, comp = line.split("\t", 1)
            elif ":" in line:
                f, comp = line.rsplit(":", 1)
            else:
                continue
            m.setdefault(canon(comp), set()).add(f)
    return m


def load_srcmod(path):
    m = {}
    for parts in read_tsv(path):
        if len(parts) >= 2:
            m.setdefault(os.path.basename(parts[0]), set()).add(parts[1])
    return m


def ko_names(dirs):
    names = set()
    for root in dirs:
        modules = {p.stem for p in root.rglob("*.ko") if p.is_file()}
        if not modules:
            raise ValueError(f"tidak ada berkas .ko di {root}")
        names.update(modules)
    return names


def similar(compat, aliases):
    out = []
    for a in aliases:
        if a != compat and (compat.startswith(a) or a.startswith(compat)):
            if min(len(a), len(compat)) >= 10:
                out.append(a)
    return sorted(set(out))[:2]


def best_file(files, comps):
    """Pilih berkas yang paling mungkin pemilik of_match (heuristik nama)."""
    keys = set()
    for c in comps.split("|"):
        tail = c.split(",")[-1].strip().lower()
        for part in re.split(r"[-_ ,]", tail):
            if len(part) >= 3:
                keys.add(part)
    def score(f):
        base = os.path.basename(f).lower()
        return (-sum(k in base for k in keys), len(f))
    return sorted(files, key=score)[0]


def group_for(comp, path):
    hay = f"{comp} {path}".lower()
    for name, pattern in GROUPS:
        if re.search(pattern, hay):
            return name
    return "Lain-lain"


def short(path):
    # Keep the path relative to the source tree across kernel releases.
    marker = (r"(?:^|/)(?:kernel_device_modules-[^/]+|vendor/mediatek/kernel_modules|"
              r"common|alps-kernel_device_modules|alps-vendor_mediatek_kernel_modules)/")
    return re.split(marker, path, maxsplit=1)[-1]


def load_base_compat(path):
    """Kumpulan compatible yang sudah ada di base DTB (untuk kolom penanda)."""
    out = set()
    for parts in read_tsv(path):
        if len(parts) >= 2:
            for c in parts[1].split("|"):
                out.add(canon(c))
    return out


def main(args):
    src_dirs, stock_dirs = module_dirs(args.src_dir, args.stock_dir)
    have_src = ko_names(src_dirs)
    have_stock = ko_names(stock_dirs)
    cmap_src, cmap_stock = load_maps(args.aliases, src_dirs, stock_dirs)
    dmap = load_src(args.dtsi) if args.dtsi else {}
    base_compat = load_base_compat(args.base_tsv) if args.base_tsv else None
    smap = load_src(args.sources)
    smod = load_srcmod(args.modules)

    rows, seen = [], set()
    for parts in read_tsv(args.nodes):
        if len(parts) < 3:
            raise ValueError(f"{args.nodes}: perlu path, compatible dan status")
        path, comps, status = parts[:3]
        if not args.include_inactive and status not in ("okay", "ok"):
            continue
        if (comps, path) in seen:
            continue
        seen.add((comps, path))
        kind, driver = classify(comps, cmap_src, cmap_stock, smap, smod,
                                have_src, have_stock, dmap)
        display = re.sub(r"^/fragment@([^/]+)/__overlay__(?=/|$)", r"frag@\1", path)
        rows.append((group_for(comps, path), display, comps, kind, driver, status))

    if args.filter:
        rows = [r for r in rows if args.filter.lower() in "".join(r[:3]).lower()]
    render(rows, base_compat, args.include_inactive)


def classify(comps, cmap_src, cmap_stock, smap, smod, have_src, have_stock, dmap):
    """Prefer module aliases. Filename and source matches are only hints."""
    cands = comps.split("|")
    if any(c in ("syscon", "simple-mfd", "simple-bus") for c in cands):
        return "dt", "—"

    keys = [canon(c) for c in cands]
    for kind, aliases in (("module", cmap_src), ("MISMATCH", cmap_stock)):
        hits = {name for key in keys for name in aliases.get(key, ())}
        if hits:
            return kind, ", ".join(f"`{m}`" for m in sorted(hits))

    files = set()
    for key in keys:
        matches = smap.get(key, set())
        files.update({f for f in matches if f.endswith(".c")} or matches)
    mods = {m for f in files for m in smod.get(os.path.basename(f), ())} - BAD_MOD_NAMES
    for kind, available in (("module", have_src), ("stock", have_stock)):
        pick = sorted(mods & available)
        if pick:
            return kind, ", ".join(f"`{m}`" for m in pick[:3])
    if files:
        return "builtin", f"`{short(best_file(sorted(files), comps))}`"
    if any(key in dmap for key in keys):
        return "dt", "—"
    close = [a for key in keys for a in similar(key, cmap_src.keys() | cmap_stock.keys())]
    if close:
        return "MISMATCH", ", ".join(f"of_match `{a}`" for a in close)
    return "?", "—"


def render(rows, base_compat, include_inactive):
    order = {name: i for i, (name, _) in enumerate(GROUPS)}
    order["Lain-lain"] = 99
    rows.sort(key=lambda r: (order.get(r[0], 98), r[1]))

    stat = Counter(row[3] for row in rows)
    scope = "semua status" if include_inactive else "status okay atau ok"
    print(f"Total node ({scope}): {len(rows)}")
    print(", ".join(f"{k}={v}" for k, v in stat.most_common()))

    columns = ["Node", "compatible", "Driver", "Asal"]
    if include_inactive:
        columns.append("Status")
    if base_compat is not None:
        columns.append("juga di base")
    cur = None
    label = {"module": "source", "stock": "**stock**", "builtin": "built-in",
             "dt": "node platform", "MISMATCH": "**MISMATCH**", "?": "tidak ada"}
    for grp, path, comps, kind, driver, status in rows:
        if grp != cur:
            cur = grp
            print(f"\n### {grp}\n")
            print("| " + " | ".join(columns) + " |")
            print("|" + "---|" * len(columns))
        cells = [f"`{path}`", f"`{comps}`", driver, label[kind]]
        if include_inactive:
            cells.append(f"`{status}`")
        if base_compat is not None:
            shared = any(canon(c) in base_compat for c in comps.split("|"))
            cells.append("ya" if shared else "**tidak**")
        print("| " + " | ".join(cell.replace("|", r"\|") for cell in cells) + " |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nodes", help="TSV dari dts-devices.py")
    parser.add_argument("aliases", help="TSV dari dt-compat-map.py")
    parser.add_argument("sources", help="indeks compatible di C dan header")
    parser.add_argument("modules", help="TSV dari src-to-module.py")
    parser.add_argument("dtsi", nargs="?", help="indeks compatible di DTS dan DTSI")
    parser.add_argument("filter", nargs="?", help="saring grup, path atau compatible")
    parser.add_argument("--src-dir", type=Path, action="append", default=[])
    parser.add_argument("--stock-dir", type=Path, action="append", default=[])
    parser.add_argument("--base-tsv", default=os.environ.get("BASE_TSV"),
                        help="tandai compatible yang juga ada di DTB dasar")
    parser.add_argument("--include-inactive", action="store_true",
                        help="sertakan semua node dan tampilkan status efektif")
    try:
        main(parser.parse_args())
    except (OSError, ValueError) as error:
        parser.error(str(error))
