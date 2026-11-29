"""Read-only 49-key reconciliation; writes review evidence, never a KiCad file.

Run from any directory with Python 3.10+; no KiCad Python or third-party package
is required. --assert-aligned makes unresolved switch positions a release gate.
--baseline compares a manually edited board with a prior proposal, permitting
only rigid translations of49 switches, including their absolute-coordinate
footprint keepouts; rotation, local geometry, nets and other board data remain
covered by a versioned parsed-content fingerprint.
"""
from __future__ import annotations

import argparse
import copy
from decimal import Decimal
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "hardware/validation/phase27"
EXPECTED = {f"SW{i}" for i in range(1, 50)}
OFFSET = (50.3, 9.33)
EPS = 0.000001


def parse_sexpr(text: str) -> list:
    """Parse lists and atoms without evaluating code or losing quoted strings."""
    tokens = re.finditer(r'\s*(\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+)', text)
    stack: list[list] = []
    root = None
    for match in tokens:
        token = match.group(1)
        if token == "(":
            node: list = []
            if stack:
                stack[-1].append(node)
            elif root is None:
                root = node
            else:
                raise ValueError("Multiple top-level S expressions")
            stack.append(node)
        elif token == ")":
            if not stack:
                raise ValueError("Unbalanced closing parenthesis")
            stack.pop()
        else:
            if not stack:
                raise ValueError("Atom outside root expression")
            if token.startswith('"'):
                # KiCad escapes quotes/backslashes; retain other literal escapes.
                token = re.sub(r'\\([\\"])', r'\1', token[1:-1])
            stack[-1].append(token)
    if stack or root is None:
        raise ValueError("Incomplete S expression")
    return root


def head(node):
    return node[0] if isinstance(node, list) and node else None


def children(node: list, name: str) -> list[list]:
    return [v for v in node if head(v) == name]


def one(node: list, name: str) -> list:
    values = children(node, name)
    if len(values) != 1:
        raise ValueError(f"Expected one {name}, found {len(values)}")
    return values[0]


def digest(data) -> str:
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(footprint: list) -> str:
    values = [p[2] for p in children(footprint, "property") if p[1] == "Reference"]
    if len(values) != 1:
        raise ValueError("Footprint does not have exactly one reference")
    return values[0]


def footprints(board: list) -> dict[str, list]:
    result = {}
    for footprint in children(board, "footprint"):
        ref = reference(footprint)
        if ref in result:
            raise ValueError(f"Duplicate footprint {ref}")
        result[ref] = footprint
    return result


def pad_nets(footprint: list) -> dict[str, str]:
    """Duplicated physical pads must retain the same logical terminal net."""
    result = {}
    for pad in children(footprint, "pad"):
        nets = children(pad, "net")
        net = nets[0][-1] if nets else ""
        number = pad[1]
        if number in result and result[number] != net:
            raise ValueError(f"Terminal {number} has inconsistent duplicated-pad nets")
        result[number] = net
    return result


def protected_fingerprint(board: list) -> str:
    """Normalize switch translation, preserving local keepout geometry/rules."""
    normalized = copy.deepcopy(board)
    for ref, fp in footprints(normalized).items():
        if ref in EXPECTED:
            at = one(fp, "at")
            for zone in children(fp,"zone"):
                for polygon in children(zone,"polygon"):
                    for point in children(one(polygon,"pts"),"xy"):
                        point[1:3]=[str((Decimal(point[i])-Decimal(at[i])).normalize()) for i in [1,2]]
            at[1:3] = ["<manual-key-X>", "<manual-key-Y>"]
    return digest(normalized)


def translate_switch(fp: list, x, y):
    """In-memory rigid translation, including absolute footprint rule areas."""
    at=one(fp,"at")
    delta=[Decimal(str(x))-Decimal(at[1]),Decimal(str(y))-Decimal(at[2])]
    for zone in children(fp,"zone"):
        for polygon in children(zone,"polygon"):
            for point in children(one(polygon,"pts"),"xy"):
                point[1:3]=[str((Decimal(point[i])+delta[i-1]).normalize()) for i in [1,2]]
    at[1:3]=[str(x),str(y)]


def board_outline(board: list) -> dict:
    lines = []
    points = []
    for node in board:
        if not isinstance(node, list) or not str(head(node)).startswith("gr_"):
            continue
        if ["layer", "Edge.Cuts"] not in node:
            continue
        if head(node) != "gr_line":
            raise ValueError("Outline is no longer the verified four-line rectangle; review transform")
        lines.append(node)
        points.extend([tuple(map(float, one(node, key)[1:3])) for key in ("start", "end")])
    if len(lines) != 4:
        raise ValueError("Expected four canonical rectangular outline edges")
    unique = sorted(set(points))
    if len(unique) != 4 or any(points.count(p) != 2 for p in unique):
        raise ValueError("Outline is not a closed four-corner loop")
    xs = sorted({p[0] for p in unique})
    ys = sorted({p[1] for p in unique})
    if len(xs) != 2 or len(ys) != 2:
        raise ValueError("Outline is not an axis-aligned rectangle")
    return {"bbox_mm": [xs[0], ys[0], xs[1], ys[1]], "width_mm": xs[1] - xs[0],
            "height_mm": ys[1] - ys[0], "parsed_edge_fingerprint": digest(lines)}


def coordinate_rows(path: Path) -> dict[str, dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    result = {r["switch"]: r for r in rows}
    if len(rows) != 49 or set(result) != EXPECTED:
        raise ValueError("Mechanical/keymap CSV must contain exactly SW1..SW49")
    return result


def geometry_checks(rows: list[dict]) -> dict:
    science = sorted({r["mechanical_y_mm"] for r in rows if r["group"] != "numerical"})
    numeric = sorted({r["mechanical_y_mm"] for r in rows if r["group"] == "numerical"})
    assert len(science) == 5 and len(numeric) == 4
    assert all(abs(b - a - 11.5) < EPS for a, b in zip(science, science[1:]))
    assert all(abs(b - a - 13.0) < EPS for a, b in zip(numeric, numeric[1:]))
    pairs = []
    for a, b in itertools.combinations(rows, 2):
        distance = math.hypot(a["mechanical_x_mm"] - b["mechanical_x_mm"],
                              a["mechanical_y_mm"] - b["mechanical_y_mm"])
        radius_sum = (a["cap_diameter_mm"] + b["cap_diameter_mm"]) / 2
        pairs.append((distance - radius_sum, a["switch"], b["switch"]))
    closest = min(pairs)
    # 0.15 is the existing CAD radial clearance, not a qualified process value.
    return {"science_row_centres_y_mm": science, "numeric_row_centres_y_mm": numeric,
            "science_pitch_mm": 11.5, "numeric_pitch_mm": 13.0,
            "minimum_cap_edge_gap_mm": round(closest[0], 6),
            "closest_cap_pair": list(closest[1:]),
            "minimum_front_opening_web_mm_with_existing_0p15_radial_clearance": round(closest[0] - .3, 6),
            "minimum_retaining_flange_edge_gap_mm_with_existing_1mm_diameter_addition": round(closest[0] - 1, 6),
            "bottom_cap_edge_y_mm": max(r["mechanical_y_mm"] + r["cap_diameter_mm"] / 2 for r in rows),
            "all_nominal_caps_nonoverlapping": closest[0] > 0,
            "qualification": "Analytical nominal XY geometry only; no printed fit, strength or switch-actuation validation"}


def compare_native(report: dict, rows: list[dict]) -> dict:
    records = report.get("keys", report.get("native_key_centres_checked"))
    if not isinstance(records, list) or len(records) != 49:
        raise ValueError("Native report lacks 49 key centres")
    native = {r["switch"]: r for r in records}
    if set(native) != EXPECTED:
        raise ValueError("Native report identities do not match SW1..SW49")
    maximum = 0.0
    for row in rows:
        actual = native[row["switch"]]
        error = math.hypot(float(actual["x_mm"]) - row["mechanical_x_mm"],
                           float(actual["y_mm"]) - row["mechanical_y_mm"])
        maximum = max(maximum, error)
        if error > EPS:
            raise ValueError(f"Native model differs from spacing CSV at {row['switch']}: {error} mm")
    result = {"keys_compared": 49, "maximum_centre_error_mm": maximum}
    for group, aliases in (("openings", ("front_openings", "openings")),
                           ("guides", ("keyed_guide_bores", "guides"))):
        source = next((name for name in aliases if name in report), None)
        if source is None:
            continue
        actual = report[source]
        if len(actual) != 49:
            raise ValueError(f"Native {group}: expected 49, found {len(actual)}")
        errors = []
        for row in rows:
            distances = [math.hypot(float(p["x_mm"]) - row["mechanical_x_mm"],
                                    float(p["y_mm"]) - row["mechanical_y_mm"]) for p in actual]
            if sum(v < EPS for v in distances) != 1:
                raise ValueError(f"Native {group} do not uniquely match {row['switch']}")
            match = actual[distances.index(min(distances))]
            dimensions = (("diameter_mm", row["front_opening_diameter_mm_existing_CAD"]),) if group == "openings" else (
                ("width_mm", row["guide_width_mm_existing_CAD"]), ("height_mm", row["guide_height_mm_existing_CAD"]))
            for name, expected in dimensions:
                if abs(float(match[name]) - expected) > EPS:
                    raise ValueError(f"Native {group} dimension {name} changed at {row['switch']}")
            errors.append(min(distances))
        result[group + "_compared"] = len(actual)
        result[group + "_maximum_centre_error_mm"] = max(errors)
    return result


def z_stack_analysis(native: dict) -> dict | None:
    """Expose datum sensitivity; never assert switch actuation from CAD bounds."""
    parameters = native.get("parameters")
    if not isinstance(parameters, dict) or "pcb_bbox_mm" not in native:
        return None

    def mm(name):
        return float(parameters[name]["value_internal_cm_or_rad"]) * 10

    names = ["pcb_front_z", "switch_nominal_height", "switch_solder_standoff_study",
             "key_rest_gap_study", "key_contact_z", "key_travel", "switch_nominal_travel",
             "key_radial_clearance", "key_stem_diameter", "key_stem_flat_width",
             "guide_slot_width", "guide_slot_height", "guide_plate_z", "guide_plate_depth",
             "key_cap_bottom", "key_flange_depth", "key_flange_extra"]
    values = {name: round(mm(name), 6) for name in names}
    actual_bbox_front = float(native["pcb_bbox_mm"][2])
    nominal_face = values["pcb_front_z"]
    contact = values["key_contact_z"]
    height, solder = values["switch_nominal_height"], values["switch_solder_standoff_study"]
    gap_nominal = nominal_face - height - solder - contact
    gap_bbox = actual_bbox_front - height - solder - contact
    return {"length_parameters_mm": values,
            "pcb_reference_minimum_z_mm": actual_bbox_front,
            "pcb_reference_min_z_minus_design_front_z_mm": round(actual_bbox_front - nominal_face, 6),
            "nominal_rest_gap_derived_mm": round(gap_nominal, 6),
            "nominal_switch_depression_at_cap_stop_mm": round(values["key_travel"] - gap_nominal, 6),
            "conditional_rest_gap_if_reference_min_z_is_switch_land_face_mm": round(gap_bbox, 6),
            "conditional_switch_depression_at_stop_if_reference_min_z_is_land_face_mm": round(values["key_travel"] - gap_bbox, 6),
            "nominal_across_flats_guide_gap_per_side_mm": round((values["guide_slot_width"] - values["key_stem_flat_width"]) / 2, 6),
            "nominal_round_stem_guide_gap_per_side_mm": round((values["guide_slot_height"] - values["key_stem_diameter"]) / 2, 6),
            "qualification": "OPEN: STEP body bounds are not yet an approved switch land/seating datum; solder, component height, board bow, hardstop tolerance, required operating stroke and permissible overtravel remain unmeasured. Both conditional calculations are sensitivity studies, not pass/fail actuation results."}


def validate_browser_geometry(browser: dict, rows: list[dict]) -> dict:
    """Verify recorded real DOM dimensions, centres, circularity and bounds."""
    region = browser["map"]
    width, height = float(region["width_mm"]), float(region["height_mm"])
    sx = float(region["content_width_px"]) / width
    sy = float(region["content_height_px"]) / height
    if abs(sx - sy) > .0001:
        raise ValueError("Browser key region does not use one uniform millimetre scale")
    buttons = {b["switch"]: b for b in browser["keys"]}
    if len(browser["keys"]) != 49 or set(buttons) != EXPECTED:
        raise ValueError("Browser does not contain exactly the 49 mapped keys")
    max_error = 0
    for row in rows:
        b = buttons[row["switch"]]
        checks = [float(b["diameter_x_px"]) - row["cap_diameter_mm"] * sx,
                  float(b["diameter_y_px"]) - row["cap_diameter_mm"] * sy,
                  float(b["left_px"]) + float(b["diameter_x_px"]) / 2 - row["mechanical_x_mm"] * sx,
                  float(b["top_px"]) + float(b["diameter_y_px"]) / 2 - (row["mechanical_y_mm"] - float(region["origin_y_mm"])) * sy]
        max_error = max(max_error, *map(abs, checks))
        if max(map(abs, checks)) > .03:
            raise ValueError(f"Browser centre/diameter error at {row['switch']}: {checks}")
        if min(float(b["left_px"]), float(b["top_px"])) < -.03 or float(b["right_px"]) > width * sx + .03 or float(b["bottom_px"]) > height * sy + .03:
            raise ValueError(f"Browser key clipped at {row['switch']}")
    return {"keys": 49, "scale_x_px_per_mm": sx, "scale_y_px_per_mm": sy,
            "maximum_centre_or_diameter_error_px": max_error,
            "all_keys_inside_region": True, "all_caps_circular": True,
            "source": "Recorded browser DOM geometry; host simulation only"}


def make_report(board: list, mechanical: dict, mapping: dict, keymap: list, native: dict | None = None) -> dict:
    fps = footprints(board)
    if not EXPECTED <= fps.keys():
        raise ValueError(f"Missing PCB switches: {sorted(EXPECTED - fps.keys())}")
    actions = {r["switch"]: r for r in keymap}
    if set(actions) != EXPECTED or len(keymap) != 49:
        raise ValueError("Firmware keymap must contain exactly 49 physical keys")
    outline = board_outline(board)
    expected_box = [5 + OFFSET[0], 14 + OFFSET[1], 90 + OFFSET[0], 177.5 + OFFSET[1]]
    if any(abs(a - b) > EPS for a, b in zip(outline["bbox_mm"], expected_box)):
        raise ValueError("PCB outline no longer matches verified mechanical reference and transform")
    rows = []
    for i in range(1, 50):
        ref = f"SW{i}"
        m, identity, action = mechanical[ref], mapping[ref], actions[ref]
        row, col = int(m["matrix_row"]) - 1, int(m["matrix_column"]) - 1
        diode = f"D{i}"
        if (m["diode"], m["matrix_row"], m["matrix_column"]) != (identity["diode"], identity["matrix_row"], identity["matrix_column"]):
            raise ValueError(f"Matrix identity CSVs disagree at {ref}")
        if (action["diode"], int(action["matrix_row"]), int(action["matrix_column"])) != (diode, row + 1, col + 1):
            raise ValueError(f"Firmware matrix identity differs at {ref}")
        sp, dp = pad_nets(fps[ref]), pad_nets(fps[diode])
        column_net, row_net, local_net = f"/KEY_COL{col}", f"/KEY_ROW{row}", f"Net-({diode}-A)"
        if sp != {"1": local_net, "2": column_net} or dp != {"1": row_net, "2": local_net}:
            raise ValueError(f"PCB switch/diode row/column net mismatch at {ref}: {sp}, {dp}")
        fp = fps[ref]
        if fp[1] != "popcalc:SW_Panasonic_EVP0AFB65_3x2.6mm":
            raise ValueError(f"Unreviewed switch footprint at {ref}: {fp[1]}")
        at = one(fp, "at")
        x, y = float(at[1]), float(at[2])
        mx = float(m["x"]) + float(m["width"]) / 2
        my = float(m["y"]) + float(m["height"]) / 2
        diameter = float(m["width"])
        if diameter != float(m["height"]):
            raise ValueError(f"Noncircular key cap at {ref}")
        if abs(float(action["centre_x_mm"]) - mx) > EPS or abs(float(action["centre_y_mm"]) - my) > EPS:
            raise ValueError(f"Host/runtime keymap physical centre differs from current mechanical layout at {ref}")
        if any(abs(float(action[name]) - float(m[name])) > EPS for name in ("x", "y", "width", "height")):
            raise ValueError(f"Host/runtime keymap bounds differ from current mechanical layout at {ref}")
        # Old CSV and firmware positions independently reproduce original PCB centres.
        if abs(float(identity["centre_x_mm"]) + OFFSET[0] - x) > EPS:
            original_xy_matches = False
        else:
            original_xy_matches = abs(float(identity["centre_y_mm"]) + OFFSET[1] - y) < EPS
        tx, ty = round(mx + OFFSET[0], 6), round(my + OFFSET[1], 6)
        dx, dy = round(tx - x, 6), round(ty - y, 6)
        rows.append({"switch": ref, "diode": diode, "matrix_row_1based": row + 1,
                     "matrix_column_1based": col + 1, "matrix_row_0based": row,
                     "matrix_column_0based": col, "row_net": row_net, "column_net": column_net,
                     "local_anode_net": local_net, "primary_action": action["action"],
                     "group": m["group"], "cap_diameter_mm": diameter,
                     "mechanical_x_mm": mx, "mechanical_y_mm": my,
                     "front_opening_diameter_mm_existing_CAD": diameter + .3,
                     "guide_width_mm_existing_CAD": 1.8, "guide_height_mm_existing_CAD": 2.4,
                     "original_pcb_x_mm": x, "original_pcb_y_mm": y,
                     "target_pcb_x_mm": tx, "target_pcb_y_mm": ty,
                     "delta_x_mm": dx, "delta_y_mm": dy,
                     "orientation_deg_preserve": float(at[3]) if len(at) > 3 else 0.0,
                     "copper_side_preserve": one(fp, "layer")[1], "footprint_preserve": fp[1],
                     "original_legacy_csv_matches_current_pcb": original_xy_matches,
                     "requires_manual_move": abs(dx) > EPS or abs(dy) > EPS})
    matrix = {(r["matrix_row_0based"], r["matrix_column_0based"]) for r in rows}
    if matrix != set(itertools.product(range(7), repeat=2)):
        raise ValueError("49 positions do not populate the original 7 x 7 electrical matrix exactly once")
    count = sum(r["requires_manual_move"] for r in rows)
    report = {"schema": 1, "status": "REVIEW_PROPOSAL_ONLY_NO_PCB_EDIT", "keys": rows,
              "unresolved_position_count": count, "aligned_position_count": 49 - count,
              "offset_kicad_minus_mechanical_mm": list(OFFSET),
              "offset_basis": "Existing Fusion actual PCB bounds: X5..90,Y14..177.5; actual KiCad Edge.Cuts X55.3..140.3,Y23.33..186.83. Independent original SW1 datum:12.5,71.02 ->62.8,80.35.",
              "board_outline": outline, "protected_fingerprint_version":2,
              "protected_board_content_fingerprint": protected_fingerprint(board),
              "board_footprint_count": len(fps),
              "track_segments": len(children(board, "segment")), "vias": len(children(board, "via")),
              "zones": len(children(board, "zone")), "geometry": geometry_checks(rows),
              "native_centre_comparison": compare_native(native, rows) if native else None,
              "firmware_keymap_physical_geometry_matches_mechanical": True,
              "keyboard_z_stack_sensitivity": z_stack_analysis(native) if native else None,
              "physical_actuation_qualification": "PENDING: coordinate agreement does not prove switch closure, stop margin, key feel, guide fastening or durability"}
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", type=Path, default=ROOT / "hardware/popcalc.kicad_pcb")
    parser.add_argument("--native-report", type=Path,
                        default=DEFAULT_OUT / "keyboard-native-current.json")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--baseline", type=Path, help="Prior keyboard-alignment.json; detects changes beyond switch XY")
    parser.add_argument("--browser-report", type=Path, help="Optional actual browser DOM measurement JSON")
    parser.add_argument("--assert-aligned", action="store_true", help="Exit 2 while any switch differs from native CAD centres")
    args = parser.parse_args(argv)
    inputs = {"board": args.board, "mechanical": ROOT / "hardware/mechanical/keypad-spacing-review/key-coordinates-proposed.csv",
              "mapping": ROOT / "hardware/docs/keyboard-mapping.csv", "keymap": ROOT / "firmware/keymap.json",
              "native": args.native_report}
    hashes_before = {name: file_digest(path) for name, path in inputs.items()}
    board = parse_sexpr(args.board.read_text(encoding="utf-8"))
    if board[0] != "kicad_pcb":
        raise ValueError("Input is not a KiCad PCB")
    report = make_report(board, coordinate_rows(inputs["mechanical"]), coordinate_rows(inputs["mapping"]),
                         json.loads(inputs["keymap"].read_text(encoding="utf-8")),
                         json.loads(inputs["native"].read_text(encoding="utf-8")))
    if args.browser_report:
        report["browser_preview_validation"] = validate_browser_geometry(
            json.loads(args.browser_report.read_text(encoding="utf-8")), report["keys"])
    if args.baseline:
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        if baseline.get('protected_fingerprint_version')!=2:
            raise ValueError('Historical fingerprint omits rigid keepout translation; regenerate a read-only baseline')
        report["baseline_comparison"] = {"path": str(args.baseline), "only_rigid_switch_translation_may_have_changed":
                report["protected_board_content_fingerprint"] == baseline["protected_board_content_fingerprint"]}
        if not report["baseline_comparison"]["only_rigid_switch_translation_may_have_changed"]:
            raise ValueError("Protected content changed beyond rigid SW1..49/owned-keepout translation; review required")
    report["input_sources"] = {name: {"path": str(path), "sha256": hashes_before[name]} for name, path in inputs.items()}
    hashes_after = {name: file_digest(path) for name, path in inputs.items()}
    if hashes_before != hashes_after:
        raise ValueError("An input changed during this read-only analysis")
    report["inputs_byte_unchanged_during_analysis"] = True
    args.output_dir.mkdir(parents=True, exist_ok=True)
    destination = args.output_dir / "keyboard-alignment.json"
    if args.baseline and destination.resolve() == args.baseline.resolve():
        raise ValueError("Use a separate output directory to preserve the baseline proposal")
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with (args.output_dir / "keyboard-move-proposal.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(report["keys"][0]))
        writer.writeheader()
        writer.writerows(report["keys"])
    summary = {k: report[k] for k in ("status", "unresolved_position_count", "aligned_position_count",
                                    "native_centre_comparison", "track_segments", "vias", "zones",
                                    "inputs_byte_unchanged_during_analysis")}
    print(json.dumps(summary, indent=2))
    return 2 if args.assert_aligned and report["unresolved_position_count"] else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, AssertionError, OSError, KeyError) as error:
        print(f"Keyboard alignment validation failed: {error}", file=sys.stderr)
        raise SystemExit(1)
