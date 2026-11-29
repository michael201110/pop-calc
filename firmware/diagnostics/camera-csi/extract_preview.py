"""Extract the last intact thumbnail from a local camera CSI monitor log."""

import argparse
from pathlib import Path
import re


WIDTH, HEIGHT = 100, 80
HEADER = f"POPCALC_GRAY8_BEGIN {WIDTH} {HEIGHT}".encode("ascii")
ROW = re.compile(rb"[0-9a-f]{200}")
FOOTER = re.compile(rb"POPCALC_GRAY8_END ([0-9a-f]{8})")


def fnv1a(data):
    checksum = 2166136261
    for value in data:
        checksum = ((checksum ^ value) * 16777619) & 0xFFFFFFFF
    return checksum


def extract(lines):
    frame = None
    last_intact = None
    for line in lines:
        line = line.rstrip(b"\r\n")
        if line == HEADER:
            frame = bytearray()
        elif frame is not None:
            footer = FOOTER.fullmatch(line)
            if footer and len(frame) == WIDTH * HEIGHT and fnv1a(frame) == int(footer[1], 16):
                last_intact = bytes(frame)
                frame = None
            elif len(frame) < WIDTH * HEIGHT and ROW.fullmatch(line):
                frame.extend(bytes.fromhex(line.decode("ascii")))
            else:
                frame = None
    return last_intact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("monitor_log", type=Path, help="ESP-IDF monitor log with CSI thumbnail markers")
    parser.add_argument("image", type=Path, help="new grayscale PGM image")
    args = parser.parse_args()
    with args.monitor_log.open("rb") as log:
        image = extract(log)
    if image is None:
        parser.error("the monitor log contains no complete checksummed thumbnail")
    with args.image.open("xb") as target:
        target.write(f"P5\n{WIDTH} {HEIGHT}\n255\n".encode("ascii") + image)


if __name__ == "__main__":
    main()
