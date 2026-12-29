#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Cari kegagalan kernel dan gangguan layar pada dmesg boot X6871."""
import argparse
from pathlib import Path
import re
import sys

STAMP = re.compile(r"^(?:<\d+>)?\[\s*(\d+\.\d+)\]")
# Pesan disaring di awal baris agar nama properti atau log TEE tidak terhitung.
FAILURES = {
    "panic atau Oops": r"Kernel panic|Internal error: |Oops[: ]|Unable to handle kernel|kernel BUG at",
    "kegagalan CFI": r"CFI failure",
    "CPU macet": r"watchdog: BUG: soft lockup|rcu: INFO: .*(?:stall|self-detected)"
                 r"|INFO: task .* blocked for more than",
    "peringatan kernel": r"WARNING: (?:CPU: \d+|[^ ]+:\d+ at )",
    "underflow atau underrun layar": r"\[DISP\].*\[IRQ\] \S+?:? ?(?:frame underflow|(?:frame |buffer )?underrun|abnormal)\b",
    "histogram AAL kosong": r"\[disp_aal\]\[ERR\]\S*hist_update.* status 0x0\b",
}
NOTES = {
    "suspend masuk": r"PM: suspend entry",
    "suspend batal": r"PM: Some devices failed to suspend",
}
LATE = 1.0


def scan(text):
    """Kembalikan rentang waktu log dan daftar kejadian per kelompok."""
    patterns = {name: re.compile(expr) for name, expr in (FAILURES | NOTES).items()}
    hits, first, last = {}, None, None
    for line in text.splitlines():
        stamp = STAMP.match(line)
        if not stamp:
            continue
        last = float(stamp[1])
        first = last if first is None else first
        for name, pattern in patterns.items():
            if pattern.search(line, stamp.end()):
                item = hits.setdefault(name, [0, last, last, line.strip()])
                item[0] += 1
                item[2] = last
    return first, last, hits


def report(text):
    first, last, hits = scan(text)
    if first is None:
        print("Tidak ada baris dmesg dengan penanda waktu.")
        return 2
    print(f"Rentang log: {first:.3f}-{last:.3f} detik")
    if first > LATE:
        print(f"PERHATIAN: detik 0-{first:.3f} tidak tercakup dan tidak ikut dinilai.")
    failed = [name for name in FAILURES if name in hits]
    for name in failed:
        count, start, end, sample = hits[name]
        print(f"GAGAL {name}: {count} baris, {start:.3f}-{end:.3f} detik")
        print(f"  {sample[:200]}")
    for name in NOTES:
        if name in hits:
            print(f"{name}: {hits[name][0]} kali")
    if not failed:
        print("Tidak ada pola kegagalan pada rentang ini.")
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dmesg", type=Path)
    path = parser.parse_args().dmesg
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        parser.error(str(error))
    return report(text)


if __name__ == "__main__":
    sys.exit(main())
