#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Cocokkan manifest aktif dan HEAD seluruh proyek dengan pin eksperimen 7.3."""

import argparse
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

BASE = "738ede0f697c93681f733c53c31c76dc0e0cd07e"
OVERLAY = Path(__file__).resolve().parents[2] / "local_manifest-7.3.xml"


def common_pins(xml=None):
    """Ambil pin fork dan pembanding ekspor AOSP dari overlay yang sama."""
    if xml is None:
        xml = ET.parse(OVERLAY).getroot()
    project = xml.find("project[@path='common']")
    if project is None:
        raise ValueError("Proyek common tidak ditemukan")
    base = project.find("annotation[@name='x-aosp-revision']")
    fork = project.get("revision", "")
    aosp = base.get("value", "") if base is not None else ""
    if fork == aosp or not all(re.fullmatch(r"[0-9a-f]{40}", pin) for pin in (fork, aosp)):
        raise ValueError("Pin fork atau pembanding AOSP tidak valid")
    return fork, aosp


def projects(xml, inherited=None):
    """Indeks proyek berdasarkan jalur, termasuk jalur warisan extend-project."""
    result = {}
    for node in xml:
        if node.tag not in ("project", "extend-project"):
            continue
        name = node.attrib["name"]
        if node.tag == "extend-project":
            path = (inherited or {})[name]
        else:
            path = node.get("path", name)
        if path in result:
            raise ValueError(f"{path} tercantum dua kali")
        revision = node.get("revision", "")
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError(f"{path} belum dikunci ke SHA lengkap ({revision})")
        result[path] = {
            "name": name,
            "revision": revision,
            "upstream": node.get("upstream"),
            "dest-branch": node.get("dest-branch"),
            "remote": node.get("remote", "aosp"),
        }
    return result


def compare(expected, actual, source):
    differences = []
    for path in sorted(expected.keys() | actual.keys()):
        if path not in actual:
            differences.append(f"{path} tidak ditemukan")
        elif path not in expected:
            differences.append(f"{path} di luar profil 7.3")
        else:
            for field, value in expected[path].items():
                found = actual[path][field]
                if found != value:
                    differences.append(f"{path} {field} harus {value}, ditemukan {found}")
    if differences:
        raise ValueError(source + "\n" + "\n".join(differences))


def compare_checkout(expected, actual, full_commit=None, vendor_commit=None):
    device = "kernel_device_modules-7.3"
    if full_commit and actual.get(device, {}).get("revision") == full_commit:
        expected = {**expected, device: {**expected[device], "revision": full_commit}}
    vendor = "vendor/mediatek/kernel_modules"
    if vendor_commit and actual.get(vendor, {}).get("revision") == vendor_commit:
        expected = {**expected, vendor: {**expected[vendor], "revision": vendor_commit}}
    compare(expected, actual, "Checkout")


def pinned_projects(ws):
    manifests = ws / ".repo/manifests"
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=manifests, text=True
    ).strip()
    if head != BASE:
        raise ValueError(f"kernel/manifest harus {BASE}, ditemukan {head}")
    base = ET.fromstring(
        subprocess.check_output(["git", "show", "HEAD:default.xml"], cwd=manifests)
    )
    paths = {p.get("name"): p.get("path", p.get("name")) for p in base.findall("project")}
    overlay = ET.parse(OVERLAY).getroot()
    common_pins(overlay)
    return projects(overlay, paths)


def verify(ws, full=False):
    expected = pinned_projects(ws)
    commit = vendor_commit = None
    if full:
        lock = OVERLAY.with_name("full.lock").read_text()
        pins = {}
        for line in lock.splitlines():
            if not line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            if key in pins or not re.fullmatch(r"[0-9a-f]{40}", value):
                raise ValueError("Pin full.lock tidak valid")
            pins[key] = value
        if pins.keys() != {"commit", "tree", "vendor_commit", "vendor_tree"}:
            raise ValueError("full.lock harus mengunci commit dan tree device serta vendor")
        commit, vendor_commit = pins["commit"], pins["vendor_commit"]
    for source, flags in (("Manifest aktif", []), ("Checkout", ["-r"])):
        output = subprocess.check_output(["repo", "manifest", *flags, "-o", "-"], cwd=ws)
        actual = projects(ET.fromstring(output))
        if flags:
            compare_checkout(expected, actual, commit, vendor_commit)
        else:
            compare(expected, actual, source)
    return len(expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ws", type=Path, default=Path.cwd(), help="Root workspace Repo 7.3")
    parser.add_argument("--full", action="store_true", help="Izinkan HEAD device pada pin full")
    parser.add_argument("--common-pin", action="store_true", help="Cetak SHA fork dari overlay")
    args = parser.parse_args()
    try:
        if args.common_pin:
            print(common_pins()[0])
            parser.exit()
        count = verify(args.ws, args.full)
    except (KeyError, ValueError, OSError, ET.ParseError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Gagal memeriksa profil 7.3 — {exc}\n")
    print(f"Manifest dan HEAD cocok dengan pin 7.3 untuk {count} proyek.")
