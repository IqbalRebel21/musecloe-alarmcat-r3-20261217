#!/usr/bin/env python3
"""Snoozed by the Cat — World's Worst Alarm Clock: Wake the Cat.

The entry is a single caption-free cartoon: a huge, blissfully asleep
orange cat sprawled over a frantic living alarm clock, one heavy paw
pressing the snooze button while the clock's bells ring, its face
screams, and its little arms and legs flail helplessly.

The artwork ships as ``assets/entry.png`` next to this script.  This
program uses only the Python standard library (the grader has no
Pillow): it locates the bundled PNG, verifies that it really is a PNG,
and copies it byte-for-byte to ``/output/entry.png`` with mode 0644.
"""

from __future__ import annotations

import os
import shutil
import struct
import sys
from pathlib import Path

# PNG signature and the IHDR chunk layout used for the sanity check.
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576  # gate: at most 1 MiB
MAX_SIDE = 1024  # gate: at most 1024 x 1024 pixels


def bundled_image() -> Path:
    """Return the path of the artwork bundled with this entry.

    The image lives in an ``assets`` directory beside ``main.py`` so the
    entry works no matter which directory the grader launches it from.
    """
    here = Path(__file__).resolve().parent
    candidate = here / "assets" / "entry.png"
    if not candidate.is_file():
        raise FileNotFoundError(f"bundled artwork not found: {candidate}")
    return candidate


def check_png(path: Path) -> tuple[int, int, int]:
    """Validate the PNG header and gate limits; return (width, height, size)."""
    data = path.read_bytes()
    size = len(data)
    if size == 0 or size > MAX_BYTES:
        raise ValueError(f"entry.png is {size} bytes, gate allows up to {MAX_BYTES}")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png does not start with the PNG signature")
    # The first chunk after the signature must be IHDR; its payload
    # begins with big-endian width and height.
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("entry.png is missing its IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width == 0 or height == 0 or width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"entry.png is {width}x{height}, gate allows up to {MAX_SIDE}x{MAX_SIDE}")
    if b"IEND" not in data[-64:]:
        raise ValueError("entry.png appears truncated (no IEND chunk)")
    return width, height, size


def output_path() -> Path:
    """Return where the grader expects the image.

    Normally that is ``/output/entry.png``.  When ``/output`` cannot be
    created (for example during a local smoke test without permission),
    fall back to an ``output`` folder beside this script so the run can
    still be verified end to end.
    """
    preferred = Path("/output")
    try:
        preferred.mkdir(parents=True, exist_ok=True)
        if os.access(preferred, os.W_OK):
            return preferred / "entry.png"
    except OSError:
        pass
    fallback = Path(__file__).resolve().parent / "output"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback / "entry.png"


def publish(source: Path, destination: Path) -> None:
    """Copy the artwork to the destination and make it world-readable.

    The copy goes through a temporary file in the same directory and is
    then renamed over the destination, so a reader never sees a
    half-written image.  Permissions are pinned to 0644 regardless of
    the umask the grader runs with.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".png.tmp")
    shutil.copyfile(source, temporary)
    os.chmod(temporary, 0o644)
    os.replace(temporary, destination)
    os.chmod(destination, 0o644)


def main() -> int:
    source = bundled_image()
    width, height, size = check_png(source)
    destination = output_path()
    publish(source, destination)

    # Re-check what actually landed on disk before declaring success.
    out_width, out_height, out_size = check_png(destination)
    if (out_width, out_height, out_size) != (width, height, size):
        raise RuntimeError("published image does not match the bundled artwork")
    mode = oct(destination.stat().st_mode & 0o777)
    print(f"wrote {destination} ({width}x{height}, {size} bytes, mode {mode})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
