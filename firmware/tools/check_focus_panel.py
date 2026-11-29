"""Check the Focus E30RA-I-MS550-N vendor example offline. No device access."""

import argparse
import hashlib
import json
from pathlib import Path
import re


EXPECTED_SHA256 = "e63a78f660e3cfbd8a0fa411c0e8266d68f92da9b6e12e91a8553017fe5a550d"
TIMING_FIELDS = {
    "hsync": "horizontal_sync_active",
    "hbp": "horizontal_backporch",
    "hfp": "horizontal_frontporch",
    "vsync": "vertical_sync_active",
    "vbp": "vertical_backporch",
    "vfp": "vertical_frontporch",
}
CALL = re.compile(
    r"(RST)\s*=\s*([01])\s*;?|"
    r"(delay|write_command|write_data)\s*\(\s*(0[xX][0-9a-fA-F]+|\d+)\s*\)\s*;?"
)


def inspect(raw, write_header=None):
    sha256 = hashlib.sha256(raw).hexdigest()
    if sha256 != EXPECTED_SHA256:
        raise ValueError(f"Unexpected Focus example SHA-256 {sha256}. Review the new source first.")
    example = raw.decode("ascii")
    source = re.sub(r"/\*.*?\*/|//[^\r\n]*", "", example, flags=re.DOTALL)
    timing = {}
    for label, field in TIMING_FIELDS.items():
        match = re.search(rf"params->{field}\s*=\s*(\d+)", source)
        if not match:
            raise ValueError(f"Missing vendor timing {field}")
        timing[label] = int(match[1])
    dimensions = re.search(r"Display resolution:\s*(\d+)\*(\d+)", source)
    pixel_clock = re.search(r"params->RGB\.PLL_CLOCK=\((\d+)\)M", source)
    if not dimensions or not pixel_clock:
        raise ValueError("Missing native raster or PLL frequency")
    width, height = map(int, dimensions.groups())
    pixel_clock_mhz = int(pixel_clock[1])
    init = re.search(r"void\s+LCD_Init\(void\)\s*\{([^{}]*)\}", source)
    if not init:
        raise ValueError("Missing LCD_Init function")

    steps = []
    remaining = init[1].strip()
    while remaining:
        call = CALL.match(remaining)
        if not call:
            raise ValueError(f"Unsupported initialization statement: {remaining.splitlines()[0]}")
        reset, reset_level, operation, value = call.groups()
        if reset:
            steps.append(("reset", int(reset_level)))
        else:
            amount = int(value, 0)
            if operation != "delay" and not 0 <= amount <= 255:
                raise ValueError("A register command or its parameter exceeds one byte")
            steps.append((operation, amount))
        remaining = remaining[call.end():].strip()

    first_command = next(index for index, step in enumerate(steps) if step[0] == "write_command")
    power_on = [("reset", 1), ("delay", 1), ("reset", 0), ("delay", 10),
                ("reset", 1), ("delay", 120)]
    if steps[:first_command] != power_on:
        raise ValueError("Unexpected reset sequence")
    if steps[-4:] != [("write_command", 0x11), ("delay", 120),
                      ("write_command", 0x29), ("delay", 25)]:
        raise ValueError("Missing DCS sleep-out, display-on or associated guard delays")

    packets = []
    for operation, amount in steps[first_command:]:
        if operation == "write_command":
            packets.append((amount, []))
        elif operation == "write_data":
            if not packets:
                raise ValueError("Parameter with no preceding command")
            packets[-1][1].append(amount)
    if dict(packets).get(0x3A) != [0x70]:
        raise ValueError("Unexpected pixel format register")

    if write_header:
        # Preserve the exact command grouping and inter-command waits from the
        # verified local vendor input without distributing the vendor table.
        rows = []
        for operation, value in steps[first_command:]:
            if operation == "write_command":
                rows.append([value, [], 0])
            elif operation == "write_data":
                if rows[-1][2]:
                    raise ValueError("Data after an inter-command delay is unsupported")
                rows[-1][1].append(value)
            else:
                rows[-1][2] += value
        write_header.parent.mkdir(parents=True, exist_ok=True)
        maximum = max(len(payload) for _, payload, _ in rows)
        lines = [
            "// Generated from the pinned Focus E30RA-I-MS550-N example.",
            "// The vendor terms apply. Use exclusively with the specified Focus LCD.",
            f"// Source SHA-256: {sha256}",
            "#pragma once",
            "#include <cstdint>",
            "namespace pc::focus {",
            f"struct Packet {{uint8_t command, size; uint16_t wait_ms; uint8_t payload[{maximum}];}};",
            "inline constexpr Packet initialization[] = {",
        ]
        for command, payload, wait in rows:
            data = ", ".join(f"0x{value:02x}" for value in payload)
            lines.append(f"    {{0x{command:02x}, {len(payload)}, {wait}, {{{data}}}}},")
        lines += ["};", "} // namespace pc::focus"]
        generated = "\n".join(lines) + "\n"
        if not write_header.is_file() or write_header.read_text(encoding="ascii") != generated:
            write_header.write_text(generated, encoding="ascii")

    line_pixels = width + timing["hsync"] + timing["hbp"] + timing["hfp"]
    lines_per_frame = height + timing["vsync"] + timing["vbp"] + timing["vfp"]
    return {
        "panel": "Focus E30RA-I-MS550-N",
        "source_sha256": sha256,
        "native_portrait": [width, height],
        "landscape": [height, width],
        "dsi_data_lanes": 2,
        "pixel_clock_mhz": pixel_clock_mhz,
        "timing_pixels_and_lines": timing,
        "refresh_hz": round(pixel_clock_mhz * 1e6 / (line_pixels * lines_per_frame), 3),
        "pixel_payload_mbps_per_lane_at_rgb888": pixel_clock_mhz * 24 / 2,
        "command_packets": len(packets),
        "parameter_bytes": sum(len(payload) for _, payload in packets),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("example", type=Path, help="official Focus initialization text file")
    parser.add_argument("--write-header", type=Path, help="generate a local firmware include from that example")
    args = parser.parse_args()
    try:
        report = inspect(args.example.read_bytes(), args.write_header)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
