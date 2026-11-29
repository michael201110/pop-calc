"""Screen the released Excellon via holes against both plotted solder masks."""
from math import hypot
import re

VIA_FUNCTION = "TA.AperFunction,Plated,PTH,ViaDrill"
COORDINATE = re.compile(r"X(-?\d+)Y(-?\d+)D0[12]\*")
HOLE = re.compile(r"X(-?\d+(?:\.\d+)?)Y(-?\d+(?:\.\d+)?)$")
VIA_BLOCK = re.compile(r"(?ms)^\t\(via(?:[ \t][^\n]*)?\n(.*?)^\t\)$")
POS = re.compile(r"\(at ([-\d.]+) ([-\d.]+)\)")


def solder_mask_regions(path):
    text = path.read_text(encoding="ascii")
    if (not all(token in text for token in ("%FSLAX46Y46*%", "%MOMM*%")) or
            re.search(r"D03\*|G0[23]\*|%LPC|%SR", text)):
        raise ValueError(f"Unsupported solder mask plot in {path}")
    regions = []
    for area in re.findall(r"(?s)G36\*(.*?)G37\*", text):
        polygon = [(int(x) / 1e6, int(y) / 1e6) for x, y in COORDINATE.findall(area)]
        if len(polygon) < 3 or area.count("D02*") != 1:
            raise ValueError(f"Unexpected solder mask region in {path}")
        xs, ys = zip(*polygon)
        regions.append(((min(xs), min(ys), max(xs), max(ys)), polygon))
    if not regions:
        raise ValueError(f"Solder mask plot has no openings in {path}")
    return regions


def via_drills(path):
    lines = path.read_text(encoding="ascii").splitlines()
    if "METRIC" not in lines or "G90" not in lines:
        raise ValueError(f"Expected metric absolute drills in {path}")
    tools = {}
    is_via_tool = False
    active_radius = None
    drills = []
    for line in lines:
        if line.startswith("; #@! TA.AperFunction,"):
            is_via_tool = VIA_FUNCTION in line
        elif definition := re.fullmatch(r"(T\d+)C(\d+(?:\.\d+)?)", line):
            if is_via_tool:
                tools[definition[1]] = float(definition[2]) / 2
        elif re.fullmatch(r"T\d+", line):
            active_radius = tools.get(line)
        elif active_radius is not None and line.startswith(("X", "Y")):
            coordinates = HOLE.fullmatch(line)
            if not coordinates:
                raise ValueError(f"Unexpected via drill at {line} in {path}")
            drills.append((float(coordinates[1]), float(coordinates[2]), active_radius))
    if not drills:
        raise ValueError(f"No via drills found in {path}")
    return drills


def distance_to_region(x, y, points):
    inside = False
    edge_distance = float("inf")
    previous = points[-1]
    for current in points:
        ax, ay = previous
        bx, by = current
        previous = current
        dx, dy = bx - ax, by - ay
        span = dx * dx + dy * dy
        if not span:
            continue
        if (ay > y) != (by > y) and x < ax + (y - ay) * dx / dy:
            inside = not inside
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / span))
        distance = hypot(x - ax - t * dx, y - ay - t * dy)
        edge_distance = min(edge_distance, distance)
    return 0.0 if inside else edge_distance


def check_via_mask(board, release):
    native_board = board.read_text(encoding="utf-8")
    filled = set()
    for block in VIA_BLOCK.findall(native_board):
        if "(filling yes)" in block and "(capping yes)" in block:
            if not (p := POS.search(block)):
                raise ValueError("Filled via without a drill location")
            filled.add((round(float(p[1]), 3), -round(float(p[2]), 3)))

    drills = via_drills(release / "drill/popcalc-PTH.drl")
    native_count = len(VIA_BLOCK.findall(native_board))
    if len(drills) != native_count:
        raise ValueError(f"Via drill count differs from board ({len(drills)} vs {native_count})")
    if not filled.issubset({(x, y) for x, y, _ in drills}):
        raise ValueError("A filled-and-capped via is missing from the drill export")
    close = []
    smallest = float("inf")
    filled_openings = set()
    for filename in ("popcalc-F_Mask.gts", "popcalc-B_Mask.gbs"):
        regions = solder_mask_regions(release / "gerbers" / filename)
        for x, y, radius in drills:
            limit = radius + 0.5
            distances = [
                distance_to_region(x, y, polygon) - radius
                for (left, bottom, right, top), polygon in regions
                if left - limit <= x <= right + limit and bottom - limit <= y <= top + limit
            ]
            if not distances:
                continue
            gap = min(distances)
            if (x, y) in filled:
                if gap <= 0:
                    filled_openings.add((x, y))
            else:
                smallest = min(smallest, gap)
                if gap < 0.0995:  # Excellon coordinates are rounded to 1 µm.
                    close.append((filename, x, y, round(gap, 6)))
    if close:
        raise ValueError(f"Unfilled via drills within 0.10 mm of a mask opening: {close[:20]}")
    if filled_openings != filled:
        raise ValueError("The solder-mask plot disagrees with the filled-and-capped via locations")
    return {
        "via_drills": len(drills),
        "minimum_unfilled_drill_to_mask_mm": round(smallest, 6),
        "filled_and_capped_vias_gerber_xy_mm": [list(xy) for xy in sorted(filled)],
    }
