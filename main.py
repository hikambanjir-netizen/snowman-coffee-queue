#!/usr/bin/env python3
"""Emit the snowman coffee-queue picture as the entry image.

The artwork ships beside this file as snowman.jpg (1024x1024 JPEG).
Running the program copies those exact bytes to entry.png inside the
output directory named by MAKEFUN_OUTPUT_DIR (default /output), so
every run is deterministic and byte-identical.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "snowman.jpg"
MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def jpeg_size(data: bytes) -> tuple[int, int]:
    """Read (width, height) from a JPEG's start-of-frame segment."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("shipped picture is not a JPEG")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker stream")
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/SOF1/SOF2 carry the size
            height, width = struct.unpack(">HH", data[pos + 5 : pos + 9])
            return width, height
        seg_len = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        pos += 2 + seg_len
    raise ValueError("no start-of-frame segment found")


def main() -> int:
    data = SOURCE.read_bytes()
    width, height = jpeg_size(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        print(f"picture too large: {width}x{height}", file=sys.stderr)
        return 1
    if len(data) > MAX_BYTES:
        print(f"picture too heavy: {len(data)} bytes", file=sys.stderr)
        return 1

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(data)

    # Read the entry back and prove it is the shipped picture, byte for
    # byte, before claiming success: same length, same hash, same size.
    written = target.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if written != data or hashlib.sha256(written).hexdigest() != digest:
        print("read-back mismatch: entry differs from shipped picture",
              file=sys.stderr)
        return 1
    if jpeg_size(written) != (width, height):
        print("read-back mismatch: entry dimensions changed",
              file=sys.stderr)
        return 1

    print(f"wrote {target} {width}x{height} {len(data)} bytes")
    print(f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
