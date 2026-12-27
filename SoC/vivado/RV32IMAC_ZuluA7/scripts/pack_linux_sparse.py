#!/usr/bin/env python3
"""Pack a Zulu Linux payload as sector-aligned literal and zero extents."""

import argparse
import struct
import zlib
from pathlib import Path

SECTOR = 512
MAX_SIZE = 0x03E00000
MIN_ZERO_SECTORS = 16
ZERO_SECTOR = bytes(SECTOR)


def pack_image(data: bytes) -> tuple[bytes, int]:
    if not 0 < len(data) <= MAX_SIZE:
        raise ValueError("input must be between 1 byte and 62 MiB")
    blocks = (len(data) + SECTOR - 1) // SECTOR
    records: list[tuple[int, int, int]] = []
    literal_start = 0
    i = 0
    zero_bytes = 0
    while i < blocks:
        start = i
        while i < blocks and data[i * SECTOR:(i + 1) * SECTOR] == ZERO_SECTOR:
            i += 1
        if i - start >= MIN_ZERO_SECTORS:
            if start > literal_start:
                records.append((1, literal_start * SECTOR, start * SECTOR))
            records.append((0, start * SECTOR, i * SECTOR))
            zero_bytes += (i - start) * SECTOR
            literal_start = i
        if i == start:
            i += 1
    if literal_start * SECTOR < len(data):
        records.append((1, literal_start * SECTOR, len(data)))

    body = bytearray()
    for kind, start, end in records:
        descriptor = bytearray(SECTOR)
        struct.pack_into("<II", descriptor, 0, kind, end - start)
        body.extend(descriptor)
        if kind == 1:
            body.extend(data[start:end])
            body.extend(bytes((-len(body)) % SECTOR))
    packed_size = SECTOR + len(body)
    if packed_size > MAX_SIZE:
        raise ValueError("packed image exceeds the loader's 62 MiB limit")
    header = bytearray(SECTOR)
    struct.pack_into("<8sIIII", header, 0, b"ZSPARSE1", len(data), packed_size,
                     len(records), zlib.crc32(body))
    struct.pack_into("<I", header, SECTOR - 4, zlib.crc32(header[:-4]))
    return bytes(header + body), zero_bytes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        data = args.input.read_bytes()
        packed, zero_bytes = pack_image(data)
        with args.output.open("xb") as output:
            output.write(packed)
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")
    print(f"Input: {len(data)} bytes; packed: {len(packed)} bytes; "
          f"zero bytes omitted: {zero_bytes}")


if __name__ == "__main__":
    main()
