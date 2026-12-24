#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Pemeriksaan pra-instalasi baca-saja identitas firmware 165SP09.

Firmware 16.3.0.155 lulus terbatas untuk uji boot.

Tidak menulis ke perangkat, tidak menjalankan fastboot, dan tidak dipanggil
otomatis oleh build atau pengemasan.
"""
import argparse
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

PROFILE = Path(__file__).resolve().parents[2]
pack = runpy.run_path(str(PROFILE / "tools/single-boot/pack.py"))
parse_firmware_build = pack["parse_firmware_build"]
read_config = pack["read_config"]
PARTITIONS = pack["PARTITIONS"]

PROPERTY_KEYS = (
    "ro.boot.slot_suffix",
    "ro.product.device",
    "ro.product.model",
    "ro.build.display.id",
    "ro.build.version.incremental",
    "ro.build.version.security_patch",
    "ro.vendor.build.security_patch",
    *(f"ro.{name}.build.version.incremental" for name in PARTITIONS),
)
DUMP_FILES = (
    ("tr_manifest/build.prop", "ro.product.device", "ro.product.model",
     "ro.build.display.id", "ro.build.version.incremental"),
    ("system/system/build.prop", "ro.system.build.version.incremental",
     "ro.build.version.security_patch"),
    ("vendor/build.prop", "ro.vendor.build.version.incremental",
     "ro.vendor.build.security_patch"),
    ("odm/etc/build.prop", "ro.odm.build.version.incremental"),
    ("product/etc/build.prop", "ro.product.build.version.incremental"),
    ("system_ext/etc/build.prop", "ro.system_ext.build.version.incremental"),
    ("vendor_dlkm/etc/build.prop", "ro.vendor_dlkm.build.version.incremental"),
    ("odm_dlkm/etc/build.prop", "ro.odm_dlkm.build.version.incremental"),
    ("system_dlkm/etc/build.prop", "ro.system_dlkm.build.version.incremental"),
)
SLOTS = ("_a", "_b")


class Reject(ValueError):
    """Identitas firmware tidak tervalidasi."""


class UsageError(RuntimeError):
    """Penggunaan atau pembacaan sumber gagal."""


def require(ok, message):
    if not ok:
        raise Reject(message)


def validate(evidence, target, *, slot=None):
    actual = evidence.get("slot")
    require(actual in SLOTS, f"Slot evidence tidak valid: {actual!r}")
    if slot is not None:
        require(actual == slot, f"Slot evidence {actual} tidak cocok slot aktif {slot}")
    props = evidence.get("properties")
    require(isinstance(props, dict), "Properties evidence hilang")
    for key in PROPERTY_KEYS:
        if key == "ro.boot.slot_suffix":
            continue
        value = props.get(key)
        require(isinstance(value, str) and value, f"Identitas kosong atau hilang: {key}")
    require(props["ro.product.device"] == target["product"],
            f"Perangkat salah: {props['ro.product.device']}")
    require(props["ro.product.model"] == target["model"],
            f"Model salah: {props['ro.product.model']}")
    try:
        parsed = parse_firmware_build(props["ro.build.display.id"])
    except ValueError as error:
        raise Reject(f"Build id firmware tidak dikenali: {props['ro.build.display.id']}") from error
    actual_build = props["ro.build.display.id"]
    result = dict(target=target["firmware_target"], build=actual_build,
                  slot=actual, device=target["product"], boot_only=False)
    if re.match(rf"{parsed['model']}-{re.escape(target['boot_only_version'])}SP[0-9]+\(", actual_build):
        require(target["model"].endswith(parsed["model"]), f"Model salah: {parsed['model']}")
        for key in ("ro.build.version.incremental",
                    *(f"ro.{name}.build.version.incremental" for name in PARTITIONS)):
            require(re.fullmatch(target["boot_only_incremental"] + "[0-9]{3}", props[key]),
                    f"Partisi campuran atau berbeda: {key}={props[key]}")
        return dict(result, boot_only=True)
    require(actual_build == target["firmware_build"] and
            parsed["target"] == target["firmware_target"] and
            parsed["op"] == target["firmware_op"],
            f"Target firmware berbeda: {actual_build}, target {target['firmware_build']}")
    require(props["ro.build.version.incremental"] == target["firmware_incremental"],
            "Incremental perangkat berbeda")
    for key in ("ro.build.version.security_patch", "ro.vendor.build.security_patch"):
        require(props[key] == target["security_patch"], f"Patch keamanan berbeda: {key}")
    for name in PARTITIONS:
        key = f"ro.{name}.build.version.incremental"
        require(props[key] == target[f"partition_{name}"],
                f"Partisi campuran atau berbeda: {name}={props[key]}")
    return result


def parse_properties(text):
    values = {}
    for row in text.splitlines():
        row = row.strip()
        if not row or row.startswith("#") or "=" not in row:
            continue
        key, value = row.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def from_dump(path, slot):
    root = Path(path)
    require(root.is_dir(), f"Direktori dump tidak ditemukan: {root.name}")
    props = {}
    for relative, *keys in DUMP_FILES:
        file = root / relative
        require(file.is_file(), f"Berkas bukti firmware hilang: {relative}")
        values = parse_properties(file.read_text())
        for key in keys:
            props[key] = values.get(key, "")
    return dict(slot=slot, properties=props)


def from_device(adb, slot):
    props = {}
    for key in PROPERTY_KEYS:
        if key == "ro.boot.slot_suffix":
            continue
        try:
            result = subprocess.run([adb, "shell", "getprop", key],
                                    capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise UsageError(f"adb gagal membaca {key}: {error}") from error
        if result.returncode:
            raise UsageError(f"adb gagal membaca {key}: {result.stderr.strip()}")
        props[key] = result.stdout.strip()
    try:
        result = subprocess.run([adb, "shell", "getprop", "ro.boot.slot_suffix"],
                                capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise UsageError(f"adb gagal membaca slot aktif: {error}") from error
    if result.returncode:
        raise UsageError(f"adb gagal membaca slot aktif: {result.stderr.strip()}")
    return dict(slot=result.stdout.strip(), properties=props)


def load_evidence(path):
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise UsageError(f"Evidence tidak dapat dibaca: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("properties"), dict):
        raise UsageError("Evidence harus berupa objek JSON dengan properties")
    return data


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--device", action="store_true", help="baca properti perangkat via adb")
    source.add_argument("--evidence", type=Path, help="berkas JSON bukti firmware")
    source.add_argument("--dump", type=Path, help="direktori dump berisi build.prop")
    parser.add_argument("--adb", default="adb", help="path biner adb untuk mode --device")
    parser.add_argument("--slot", choices=SLOTS, help="slot aktif yang harus cocok")
    args = parser.parse_args(argv)
    if args.dump and not args.slot:
        parser.error("--dump memerlukan --slot")
    return args


def main(argv=None):
    args = arguments(argv)
    try:
        target = read_config()
        if args.device:
            evidence = from_device(args.adb, args.slot)
        elif args.dump:
            evidence = from_dump(args.dump, args.slot)
        else:
            evidence = load_evidence(args.evidence)
        result = validate(evidence, target, slot=args.slot)
    except Reject as error:
        print(f"GAGAL: {error}", file=sys.stderr)
        return 1
    except (UsageError, ValueError) as error:
        print(f"GALAT: {error}", file=sys.stderr)
        return 2
    if result["boot_only"]:
        print(f"PERINGATAN: target paket {result['target']}. Firmware ini hanya untuk "
              "uji boot, fungsi perangkat belum diuji.", file=sys.stderr)
    print(f"{'LULUS TERBATAS' if result['boot_only'] else 'LULUS'} target={result['target']} build={result['build']} "
          f"slot={result['slot']} perangkat={result['device']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
