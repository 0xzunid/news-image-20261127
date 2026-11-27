#!/usr/bin/env python3
"""news-image-20261127 entrypoint.

Copies the bundled front-page image for Friday 27 November 2026 to
$MAKEFUN_OUTPUT_DIR/entry.png, verifying it before and after the copy.

Check order (structural first, digest last): the PNG magic, the IHDR
dimensions, the closing IEND chunk and the byte size are all checked
before the pinned SHA-256, so a truncated or wrong-size file fails fast
with a clear reason instead of a bare digest mismatch.

Standard library only; no network. Deterministic: both runs write the
same bytes.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

# Pinned identity of the bundled image (see entry.png in this repo).
EXPECTED_SHA256 = "71bb408b627c4db16447cade62b4d1f79a581f19559b81dcee30faac077f98ab"
EXPECTED_BYTES = 144846
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1048576  # the competition's 1 MiB cap; the pinned size is far under it

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
IEND_TAIL = b"\x00\x00\x00\x00IEND\xaeB`\x82"


class ImageProblem(Exception):
    """Raised when the bundled or placed image fails a check."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_png(data: bytes, label: str) -> None:
    """Validate a PNG byte string: magic, IHDR size, IEND tail, size, digest."""
    if len(data) < len(PNG_MAGIC) + 25 + len(IEND_TAIL):
        raise ImageProblem(f"{label}: too short ({len(data)} bytes)")
    if data[:8] != PNG_MAGIC:
        raise ImageProblem(f"{label}: bad PNG magic")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ImageProblem(
            f"{label}: expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}, "
            f"got {width}x{height}"
        )
    if data[-12:] != IEND_TAIL:
        raise ImageProblem(f"{label}: missing or corrupt IEND chunk")
    if len(data) != EXPECTED_BYTES:
        raise ImageProblem(
            f"{label}: expected {EXPECTED_BYTES} bytes, got {len(data)}"
        )
    if len(data) > MAX_BYTES:
        raise ImageProblem(f"{label}: {len(data)} bytes exceeds the 1 MiB cap")
    if digest(data) != EXPECTED_SHA256:
        raise ImageProblem(f"{label}: sha256 mismatch")


def bundled_bytes() -> bytes:
    here = Path(__file__).resolve().parent
    path = here / "entry.png"
    try:
        return path.read_bytes()
    except OSError as exc:
        raise ImageProblem(f"cannot read bundled entry.png: {exc}") from exc


def output_path() -> Path:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return Path(out_dir) / "entry.png"


def deliver() -> Path:
    data = bundled_bytes()
    check_png(data, "bundled entry.png")
    dest = output_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    placed = dest.read_bytes()
    check_png(placed, f"placed {dest}")
    if placed != data:
        raise ImageProblem(f"placed {dest}: bytes differ from bundled image")
    return dest


def main() -> int:
    try:
        dest = deliver()
    except ImageProblem as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(
        f"entry.png placed at {dest}: {EXPECTED_BYTES} bytes, "
        f"sha256 {EXPECTED_SHA256}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
