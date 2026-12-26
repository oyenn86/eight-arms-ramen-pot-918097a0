#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot - validate the artwork gate, then write /output/entry.png.

Gate: intact PNG, exactly 1024x1024, at most 1 MiB. Stdlib only, so the
grader needs no imaging library. The output is written atomically (temp
file in the output directory, then os.replace) so entry.png is never
observed half-written.
"""
import os
import struct
import tempfile
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
EXPECTED = 1024


def validate(data: bytes) -> tuple[int, int]:
    if not (0 < len(data) <= MAX_BYTES):
        raise ValueError(f"artwork size {len(data)} outside 1..{MAX_BYTES} bytes")
    if len(data) < 33 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("artwork is not a PNG file")
    ihdr_length = struct.unpack(">I", data[8:12])[0]
    if data[12:16] != b"IHDR" or ihdr_length < 13:
        raise ValueError("artwork PNG is missing a valid IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width != EXPECTED or height != EXPECTED:
        raise ValueError(f"artwork is {width}x{height}, expected {EXPECTED}x{EXPECTED}")
    if b"IEND" not in data[-32:]:
        raise ValueError("artwork PNG looks truncated (no IEND chunk)")
    return width, height


def main() -> None:
    here = Path(__file__).resolve().parent
    source = here / "artwork.png"
    data = source.read_bytes()
    width, height = validate(data)

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    # Write atomically: a temp file in the same directory, then os.replace,
    # so entry.png is never observed half-written or truncated.
    fd, tmp_name = tempfile.mkstemp(
        dir=output_dir, prefix=".entry-", suffix=".tmp"
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as tmp_file:
            tmp_file.write(data)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, destination)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    print(f"wrote {destination}: {width}x{height} PNG, {len(data)} bytes")


if __name__ == "__main__":
    main()
