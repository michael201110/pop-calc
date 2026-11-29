from hashlib import sha256
import json
from math import dist
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


HARDWARE = Path(__file__).resolve().parents[1]
STUDY = HARDWARE / "validation/stock-camera"
PACKAGE = HARDWARE / "camera-flex-thin"
BOARD = HARDWARE / "validation/thin-redesign/pcb/popcalc.kicad_pcb"


def thin_board_pads():
    board = BOARD.read_text(encoding="utf-8")
    footprint = board.split('(footprint "Connector_popcalc:CameraFlex_SolderTail_1x15_P1.00mm"', 1)[1]
    footprint = footprint.split('\n\t(footprint ', 1)[0]
    assert '(property "Reference" "J60"' in footprint
    origin = tuple(map(float, re.search(r'\(at ([\d.]+) ([\d.]+)\)', footprint).groups()))
    pads = []
    for pad in re.split(r'\(pad ', footprint)[1:]:
        number = int(re.match(r'"(\d+)" smd rect', pad)[1])
        x, y = map(float, re.search(r'\(at ([-\d.]+) ([-\d.]+)\)', pad).groups())
        size = list(map(float, re.search(r'\(size ([\d.]+) ([\d.]+)\)', pad).groups()))
        net = re.search(r'\(net "([^"]+)"\)', pad)[1]
        assert '(layers "F.Cu" "F.Mask")' in pad
        pads.append({"pad": number, "net": net, "kicad_xy_mm": [origin[0] + x, origin[1] + y], "size_xy_mm": size})
    assert origin == (120.60, 49.50)
    assert [p["pad"] for p in pads] == list(range(1, 16))
    return pads


def path_coordinates(stations, nominal_length):
    distances = [0.0]
    for first, second in zip(stations, stations[1:]):
        distances.append(distances[-1] + dist(first[1:3], second[1:3]))
    assert abs(distances[-1] - nominal_length) < .03
    return [(x - 119.50, nominal_length * arc / distances[-1], width) for (x, _, _, _, width, _), arc in zip(stations, distances)]


def polyline(layer, points):
    result = ["0", "LWPOLYLINE", "100", "AcDbEntity", "8", layer, "100", "AcDbPolyline", "90", str(len(points)), "70", "1"]
    for x, y in points:
        result.extend(("10", f"{x:.6f}", "20", f"{y:.6f}"))
    return result


def rectangle(x, y, width, height):
    return [(x, y), (x + width, y), (x + width, y + height), (x, y + height)]


def flat_dxf(pads, path):
    right = [(x + width / 2, y) for x, y, width in path]
    left = [(x - width / 2, y) for x, y, width in reversed(path)]
    outline = [(-9.05, -6.50), (9.05, -6.50), (9.05, 0), *right, *left, (-9.05, 0)]
    entities = polyline("OUTLINE", outline)
    entities += polyline("MOVING_STIFFENER", rectangle(-9.05, -6.50, 18.1, 6.50))
    entities += polyline("MOVING_SOCKET_ENVELOPE", rectangle(-8.90, -6.20, 17.8, 5.60))
    thick_start = 29.45
    start_center = 1.10 * thick_start / 33.50
    entities += polyline("FIXED_TAIL_REINFORCEMENT", [(start_center - 8, thick_start), (start_center + 8, thick_start), (9.10, 33.50), (-6.90, 33.50)])
    for pad in pads:
        x, y = pad["kicad_xy_mm"]
        width, length = pad["size_xy_mm"]
        entities += polyline("J60_LAND_REFERENCE", rectangle(x - 119.5 - width / 2, 33.50 + 48.65 - y - length / 2, width, length))
    lines = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1015", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
             "0", "SECTION", "2", "ENTITIES", *entities, "0", "ENDSEC", "0", "EOF"]
    return "\n".join(lines) + "\n"


def main():
    evidence = json.loads((STUDY / "fit-evidence.json").read_text(encoding="utf-8"))
    board_key = str(BOARD.relative_to(HARDWARE.parent).as_posix())
    assert sha256(BOARD.read_bytes()).hexdigest() == evidence["source_sha256"][board_key]
    pads = thin_board_pads()
    path = path_coordinates(evidence["poses"]["0.0"]["stations"], evidence["length_yz_mm"])
    data = {
        "status": "Request for supplier layout and samples. Physical and manufacturing approval pending.",
        "camera": "Waveshare RPi FPC Camera (B), SKU 20869, integral OV5647 flex",
        "step_axes": "KiCad X, negative KiCad Y, height Z from rear PCB datum, in mm",
        "dxf_axes": "X transverse from moving connector centerline, Y developed length from end of stiffened launch, in mm",
        "moving_socket": {"reference_mpn": "HFW15R-1STE1H1LF", "style": "15-way 1.00 mm bottom-contact tin non-ZIF", "select_contact_face_and_plating_after_sample_check": True,
                          "maximum_modeled_mm": [17.8, 5.6, 2.0], "mount_z_mm": 1.9592,
                          "mouth_retracted_kicad_xy_mm": [119.50, 54.40], "mouth_deployed_kicad_xy_mm": [119.50, 46.40],
                          "nominal_tongue_insertion_mm": 3.70, "connector_tongue_thickness_mm": [0.25, 0.35],
                          "launch_envelope_mm": [18.1, 6.5, 0.38]},
        "rolling_body": {"developed_yz_datum_length_mm": evidence["length_yz_mm"], "modeled_free_thickness_mm": 0.12,
                         "max_width_mm": 16.0, "neck_width_mm": evidence["neck_mm"], "neck_jog_mm": evidence["neck_inboard_mm"],
                         "min_dynamic_neutral_radius_mm": evidence["min_rolling_radius_mm"], "stroke_mm": evidence["stroke_mm"],
                         "nominal_glass_gap_mm": evidence["glass_margin_mm"]},
        "fixed_termination": {"reference": "J60 thin-redesign main board", "pad_pitch_mm": 1.0, "board_layers": ["F.Cu", "F.Mask"],
                              "modeled_tail_tip_kicad_xyz_mm": [120.60, 48.65, 1.1342], "nominal_land_overlap_mm": 1.85,
                              "modeled_tail_thickness_mm": 0.30, "modeled_thickness_transition_dxf_y_mm": [29.0, 29.45],
                              "pads": pads, "pin_12": "Open on host PCB. Confirm module-specific function and oscillator.",
                              "moving_pin_mapping": "Bind actual connector pin order after seeing the conductive face and confirming continuity."},
        "impedance_ohms_differential": 100,
        "pairs_by_j60_pad": [[2, 3], [5, 6], [8, 9]],
        "conformance": ["Return a marked harness drawing, connector part and plating, CSI stack and impedance evidence.",
                        "Provide installed radius and dynamic life evidence, full tolerance stack and the termination and retention method.",
                        "Validate the fit with actual display, camera and motor assembly before enclosing a powered system."],
        "source_sha256": evidence["source_sha256"],
    }
    (PACKAGE / "interface.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    (PACKAGE / "flat-profile.dxf").write_text(flat_dxf(pads, path), encoding="ascii")
    contents = {file.name: file for file in (PACKAGE / "README.md", PACKAGE / "interface.json", PACKAGE / "flat-profile.dxf")}
    contents.update({f"models/{file.name}": file for file in sorted(STUDY.glob("*.step"))})
    contents["evidence/fit-evidence.json"] = STUDY / "fit-evidence.json"
    contents["evidence/camera-travel.svg"] = STUDY / "camera-travel.svg"
    archive = HARDWARE / "camera-flex-thin-quote.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zip_file:
        for name, file in contents.items():
            zip_file.writestr(ZipInfo(f"camera-flex-thin/{name}"), file.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as zip_file:
        assert len(zip_file.namelist()) == 10
        assert zip_file.testzip() is None
    archive.with_suffix(".zip.sha256").write_text(f"{sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n", encoding="ascii")
    print(archive)


if __name__ == "__main__":
    main()
