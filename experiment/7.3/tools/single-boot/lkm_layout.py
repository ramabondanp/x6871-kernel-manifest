# SPDX-License-Identifier: GPL-2.0-only
"""Compare aggregate layouts in two standalone little-endian BTF blobs."""
from collections import defaultdict
import struct


def layouts(data):
    magic, version, _, base, start, size, strings, length = struct.unpack_from("<HBB5I", data)
    if (magic != 0xeb9f or version != 1 or start + size > strings
            or base + strings + length > len(data)):
        raise ValueError("Header BTF tidak valid")

    def name(index):
        pos = base + strings + index
        return data[pos:data.index(b"\0", pos, base + strings + length)].decode()

    # BTF_KIND_* payload sizes in bytes (include/uapi/linux/btf.h).
    fixed = {1: 4, 2: 0, 3: 12, 7: 0, 8: 0, 9: 0, 10: 0, 11: 0,
             12: 0, 14: 4, 16: 0, 17: 4, 18: 0}
    repeated = {4: 12, 5: 12, 6: 8, 13: 8, 15: 12, 19: 12}
    pos = base + start
    types = [None]
    arrays = {}
    while pos < base + start + size:
        label, info, value = struct.unpack_from("<III", data, pos)
        kind, count = (info >> 24) & 31, info & 65535
        pos += 12
        members = []
        if kind == 3:
            element, _, count_elements = struct.unpack_from("<III", data, pos)
            arrays[len(types)] = (element, count_elements)
        if kind in (4, 5):
            for i in range(count):
                field, ref, bits = struct.unpack_from("<III", data, pos + i * 12)
                width = bits >> 24 if info >> 31 else 0
                members.append((name(field), ref, bits & 0xffffff if info >> 31 else bits, width))
        types.append((kind, name(label) if members else "", value, members))
        pos += fixed[kind] if kind in fixed else repeated[kind] * count
    if pos != base + start + size:
        raise ValueError("Ukuran BTF tidak valid")

    def member_layout(ref):
        kind, label, value, _ = types[ref]
        if kind in (8, 9, 10, 11, 18):  # typedef, qualifiers, type tag
            return member_layout(value)
        if kind == 2:
            return 8  # arm64 pointer, never follow cycles through pointees
        if kind == 3:
            element, count = arrays[ref]
            return count, member_layout(element)
        if kind in (4, 5) and not label:
            return kind, signature(types[ref])
        return value

    def signature(entry):
        _, _, size, fields = entry
        return size, tuple((key, offset, width, member_layout(ref))
                           for key, ref, offset, width in fields)

    result = defaultdict(set)
    for entry in types[1:]:
        kind, label, _, members = entry
        if label and members:
            result[kind, label].add(signature(entry))
    return result


def compare(kernel, module):
    shared = kernel.keys() & module.keys()
    if not shared:
        raise ValueError("Tidak ada layout bersama antara kernel dan KernelSU")
    bad = []
    for key in sorted(shared):
        for size, fields in module[key] - kernel[key]:
            expected, other = min(kernel[key], key=lambda item: abs(item[0] - size))
            diff = next((f for f in fields if f not in other), None)
            detail = ""
            if diff:
                prior = next((f for f in other if f[0] == diff[0]), None)
                detail = (f", anggota {diff[0] or '<anonim>'}, offset/lebar bit "
                          f"{diff[1:3]} vs {prior and prior[1:3]}")
            bad.append(f"{key[1]}: ukuran modul/kernel {size}/{expected}{detail}")
    if bad:
        raise ValueError("Layout KernelSU berbeda dari kernel:\n" + "\n".join(bad))
    return len(shared)
