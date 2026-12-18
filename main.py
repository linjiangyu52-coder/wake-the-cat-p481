#!/usr/bin/env python3
"""Heavy Machinery, One Eyelid.

Entry for the make.fun competition "World's Worst Alarm Clock: Wake the
Cat". The bundled picture shows a tiny, panicking twin-bell alarm clock
operating a miniature construction crane whose hook is prying open one
eyelid of a huge orange cat that keeps snoring, sleep bubble intact:
heavy machinery deployed against a single eyelid, and it is still not
working.

The program validates the bundled JPEG (a whole 1024x1024 image of at
most 1 MiB, as the competition gate requires) and writes it atomically
to /output/entry.png. Standard library only; no network.
"""

import hashlib
import os
import struct
import sys
import tempfile

MAX_BYTES = 1024 * 1024
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
SOURCE_NAME = "cat.jpg"
OUTPUT_PATH = "/output/entry.png"

# Start-of-frame markers that carry the picture dimensions.
SOF_MARKERS = frozenset({0xC0, 0xC1, 0xC2})


def jpeg_dimensions(data):
    """Return (width, height) parsed from a JPEG's start-of-frame segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("bundled picture is not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG: expected marker at byte {pos}")
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if marker == 0xDA:  # start of scan: dimensions already passed
            break
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            raise ValueError("corrupt JPEG: segment runs past end of file")
        if marker in SOF_MARKERS:
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    raise ValueError("corrupt JPEG: no start-of-frame segment found")


def load_picture(path):
    """Read the bundled picture and check it against the gate's rules."""
    with open(path, "rb") as handle:
        data = handle.read()
    if not data:
        raise ValueError("bundled picture is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"bundled picture is {len(data)} bytes, over the {MAX_BYTES} cap"
        )
    if data[-2:] != b"\xff\xd9":
        raise ValueError("bundled picture is truncated (missing EOI marker)")
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"bundled picture is {width}x{height}, "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    return data


def write_atomically(path, data):
    """Write data to path via a temp file in the same directory."""
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    data = load_picture(os.path.join(here, SOURCE_NAME))
    write_atomically(OUTPUT_PATH, data)
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {OUTPUT_PATH}: {len(data)} bytes, "
          f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT} JPEG, sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
