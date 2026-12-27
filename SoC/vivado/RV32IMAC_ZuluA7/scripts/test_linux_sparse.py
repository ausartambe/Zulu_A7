#!/usr/bin/env python3
"""Exercise sparse packing and the actual C decoder."""

import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

from pack_linux_sparse import SECTOR, pack_image

HARNESS = Path(sys.argv.pop(1)).resolve()


class SparseImageTests(unittest.TestCase):
    def run_decoder(self, packed: bytes, expected: bytes, success: bool) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "packed").write_bytes(packed)
            (root / "expected").write_bytes(expected)
            subprocess.run([str(HARNESS), str(root / "packed"),
                            str(root / "expected"), "1" if success else "0"],
                           check=True)

    def test_round_trip_and_word_tails(self) -> None:
        for tail in range(4):
            data = (bytes(range(256)) * 3 + bytes(17 * SECTOR) +
                    bytes(range(255, -1, -1)) + b"x" * tail)
            packed, omitted = pack_image(data)
            self.assertGreaterEqual(omitted, 16 * SECTOR)
            self.run_decoder(packed, data, True)

    def test_no_zero_runs_and_all_zero(self) -> None:
        for data in (b"abc", os.urandom(2049), bytes(19 * SECTOR)):
            self.run_decoder(pack_image(data)[0], data, True)

    def test_packer_does_not_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input"
            target = root / "output"
            source.write_bytes(b"payload")
            target.write_bytes(b"preserve")
            result = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("pack_linux_sparse.py")),
                 str(source), str(target)],
                capture_output=True, text=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("error:", result.stderr)
            self.assertEqual(target.read_bytes(), b"preserve")

    def test_corruption_and_bounds(self) -> None:
        data = bytes(range(256)) * 2 + bytes(16 * SECTOR) + b"tail"
        original, _ = pack_image(data)
        mutations = []
        bad = bytearray(original)
        bad[8] ^= 1
        mutations.append(bad)
        bad = bytearray(original)
        bad[2 * SECTOR + 42] ^= 1
        mutations.append(bad)
        mutations.append(original[:-SECTOR])
        bad = bytearray(original)
        struct.pack_into("<I", bad, SECTOR, 9)
        struct.pack_into("<I", bad, 20, zlib.crc32(bad[SECTOR:]))
        struct.pack_into("<I", bad, SECTOR - 4, zlib.crc32(bad[:SECTOR - 4]))
        mutations.append(bad)
        bad = bytearray(original)
        struct.pack_into("<I", bad, SECTOR + 4, len(data) + 1)
        struct.pack_into("<I", bad, 20, zlib.crc32(bad[SECTOR:]))
        struct.pack_into("<I", bad, SECTOR - 4, zlib.crc32(bad[:SECTOR - 4]))
        mutations.append(bad)
        for packed in mutations:
            with self.subTest(length=len(packed)):
                self.run_decoder(bytes(packed), data, False)

    def test_real_payload(self) -> None:
        path = os.environ.get("SPARSE_REAL_PAYLOAD")
        if not path:
            self.skipTest("SPARSE_REAL_PAYLOAD not set")
        data = Path(path).read_bytes()
        packed, omitted = pack_image(data)
        self.assertGreater(omitted, 18_000_000)
        self.run_decoder(packed, data, True)
        print(f"Real payload: {len(data)} -> {len(packed)} bytes; "
              f"omitted {omitted} zero bytes")


if __name__ == "__main__":
    unittest.main()
