#!/usr/bin/env python3
"""Deliver the 6 December news-image entry to the grading output folder.

The entry artwork is bundled next to this script as ``entry.png``.  This
program checks that the bundled file really is a PNG inside the
competition limits, then moves it into the output directory as
``entry.png`` in a way the grader can read no matter which user it runs
as.  The output directory comes from ``MAKEFUN_OUTPUT_DIR`` and falls
back to ``/output`` when that variable is unset.
"""

import hashlib
import os
import struct
import sys

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_FILE_SIZE = 1024 * 1024          # 1 MiB
MAX_SIDE = 1024                      # longest allowed width / height
BUNDLED_NAME = "entry.png"


def bundled_path():
    """Absolute path of the PNG shipped beside this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, BUNDLED_NAME)


def read_ihdr_size(data):
    """Return (width, height) from the PNG IHDR chunk.

    A PNG starts with an 8-byte signature, then a 4-byte chunk length,
    the 4-byte chunk type ``IHDR``, and finally the width and height as
    two big-endian 32-bit integers.
    """
    if len(data) < 24:
        raise ValueError("file too short to hold a PNG header")
    if data[12:16] != b"IHDR":
        raise ValueError("first chunk is not IHDR")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def validate(data):
    """Reject anything that is not a small, well-formed PNG."""
    if data[:8] != PNG_MAGIC:
        raise ValueError("bad PNG signature")
    if len(data) > MAX_FILE_SIZE:
        raise ValueError(
            "file is %d bytes, over the %d-byte limit"
            % (len(data), MAX_FILE_SIZE)
        )
    width, height = read_ihdr_size(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(
            "image is %dx%d, over the %dx%d limit"
            % (width, height, MAX_SIDE, MAX_SIDE)
        )
    return width, height


def deliver(source_bytes, out_dir):
    """Stage the bytes, atomically rename them, and make them readable."""
    os.makedirs(out_dir, exist_ok=True)
    final_path = os.path.join(out_dir, BUNDLED_NAME)
    staging_path = final_path + ".part"
    with open(staging_path, "wb") as handle:
        handle.write(source_bytes)
    # os.replace is atomic on one filesystem, so the grader never sees
    # a half-written entry.png.
    os.replace(staging_path, final_path)
    # The grader reads as a different user, so the file must be
    # world-readable.
    os.chmod(final_path, 0o644)
    return final_path


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    with open(bundled_path(), "rb") as handle:
        source_bytes = handle.read()
    width, height = validate(source_bytes)
    print("source: %s (%d bytes, %dx%d)"
          % (BUNDLED_NAME, len(source_bytes), width, height))
    source_digest = hashlib.sha256(source_bytes).hexdigest()
    final_path = deliver(source_bytes, out_dir)
    with open(final_path, "rb") as handle:
        delivered = handle.read()
    digest = hashlib.sha256(delivered).hexdigest()
    if digest != source_digest:
        raise ValueError("delivered file does not match the bundled source")
    print("delivered: %s" % final_path)
    print("sha256: %s" % digest)
    print("size: %d" % len(delivered))
    return 0


if __name__ == "__main__":
    sys.exit(main())
