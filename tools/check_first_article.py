"""Check that the shipped pop!calc first-article files agree with each other."""

import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

from check_pcb_via_mask import check_via_mask


ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def board_fit_fingerprint(native):
    # STEP registration does not use track/zone graphics. Only the two specified
    # same-envelope 0603 capacitors can change the footprint's electrical fields.
    outline_and_footprints = re.sub(rb"(?ms)^\t\((?:segment|arc|zone)\s.*?^\t\)\n",
                                   b"", native.replace(b"\r\n", b"\n"))

    def capacitor(block):
        if re.search(rb'(?m)^\t\t\(property "Reference" "C10[01]"', block[0]):
            return re.sub(
                rb'(?m)^(\t\t\(property "(?:Value|MPN)") "[^"\n]*"',
                rb'\1 ""',
                block[0],
            )
        return block[0]

    geometry = re.sub(rb"(?ms)^\t\(footprint [^\n]+\n.*?^\t\)$", capacitor, outline_and_footprints)
    tokens = re.findall(rb'"(?:\\.|[^"\\])*"|[()]|[^()\s"]+', geometry)
    return sha256(b"\x00".join(tokens))


def archive_contents(path, folder=None):
    checksum = path.with_suffix(".zip.sha256").read_text().split()[0]
    require(sha256(path.read_bytes()) == checksum, f"Checksum mismatch for {path.name}")
    with ZipFile(path) as archive:
        require(archive.testzip() is None, f"Corrupt archive {path.name}")
        members = {item.filename for item in archive.infolist() if not item.is_dir()}
        if folder:
            sources = {f"{folder.name}/{item.relative_to(folder).as_posix()}": item
                       for item in folder.rglob("*")
                       if item.is_file() and item.suffix not in (".kicad_prl", ".lck")}
            require(members == sources.keys(), f"File list differs for {path.name}")
            for name, item in sources.items():
                require(archive.read(name) == item.read_bytes(), f"Stale packaged file {name}")
    return len(members)


def check_ipc356(path):
    test_data = path.read_text(encoding="ascii").splitlines()
    records = [row for row in test_data if row[:3] in ("317", "327", "367")]
    require(records and test_data[-1] == "999" and all(
        len(row) == 80 and row[71:73] == " S" and row[73] in "0123"
        for row in records
    ), f"Invalid IPC-D-356 test records in {path}")
    return len(records)


def check_rev1_exports(cli, board, fabrication):
    """Compare a fresh CAM export with the Rev1 release, ignoring export dates."""
    def run(*args):
        result = subprocess.run(
            [cli, *map(str, args)], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=120,
        )
        require(result.returncode == 0,
                f"KiCad {' '.join(map(str, args[:3]))} failed: {(result.stderr or result.stdout).strip()}")
        return result.stdout.strip()

    def comparable(path, date_headers):
        if path.suffix == ".gbrjob":
            job = load_json(path)
            del job["Header"]["CreationDate"]
            return job
        return [line for line in path.read_text(encoding="utf-8-sig").splitlines()
                if not line.startswith(date_headers)]

    require(run("version") == "10.0.5", "Rev1 plot comparison requires KiCad CLI 10.0.5")
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"
    with TemporaryDirectory(prefix="popcalc-rev1-") as directory:
        output = Path(directory)
        run("pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask",
            "--check-zones", "-o", str(output / "gerbers") + os.sep, board)
        run("pcb", "export", "drill", "--excellon-separate-th",
            "-o", str(output / "drill") + os.sep, board)
        for folder, dates in (
            ("gerbers", ("%TF.CreationDate,", "G04 Created by KiCad ")),
            ("drill", ("; DRILL file KiCad ", "; #@! TF.CreationDate,")),
        ):
            planned = {path.name: path for path in (fabrication / folder).iterdir()}
            plotted = {path.name: path for path in (output / folder).iterdir()}
            require(plotted.keys() == planned.keys(), f"Fresh {folder} output has a different file list")
            for name, path in planned.items():
                require(comparable(plotted[name], dates) == comparable(path, dates),
                        f"Fresh output differs from released {name}")

        placement_file = output / "placement.csv"
        run("pcb", "export", "pos", "--side", "front", "--format", "csv", "--units", "mm",
            "--smd-only", "--exclude-dnp", "-o", placement_file, board)
        require(load_csv(placement_file) == load_csv(fabrication / "assembly/kicad-placement.csv"),
                "Fresh front placements differ from the release")

        ipc_file = output / "popcalc.ipc356"
        run("pcb", "export", "ipcd356", "-o", ipc_file, board)
        released_ipc = fabrication / "check/popcalc.ipc356"
        # The release uses fixed-width mask annotations. Compare the test
        # records through rotation, including all four unplated (367) features.
        prefixes = ("317", "327", "367")
        fresh_ipc = comparable(ipc_file, ("C ",))
        expected_ipc = comparable(released_ipc, ("C ",))
        require([row for row in fresh_ipc if not row.startswith(prefixes)] ==
                [row for row in expected_ipc if not row.startswith(prefixes)] and
                Counter(row[:71] for row in fresh_ipc if row.startswith(prefixes)) ==
                Counter(row[:71] for row in expected_ipc if row.startswith(prefixes)),
                "Fresh IPC-D-356 records differ from the release")


def check_rev1_schematic(hardware, check):
    # Verify the archived files against their original release paths.
    def release_path(path):
        return (Path("hardware") / path.relative_to(hardware)).as_posix()
    root_schematic = hardware / "popcalc.kicad_sch"
    sheets = [root_schematic, *sorted((hardware / "schematics").glob("*.kicad_sch"))]
    board = hardware / "popcalc.kicad_pcb"
    inputs = sheets + [
        board, root_schematic.with_suffix(".kicad_pro"),
        root_schematic.with_suffix(".kicad_dru"), hardware / "fp-lib-table",
        hardware / "sym-lib-table", hardware / "libraries/symbols/popcalc.kicad_sym",
    ]
    relative_source = release_path(root_schematic)
    proof = load_json(check / "release-source.json")
    require(proof["source"] == relative_source and proof["inputs_sha256"] == {
        release_path(path): sha256(path.read_bytes()) for path in inputs
    }, "Rev1 release provenance differs from the project source")

    raw_netlist = (check / "schematic-netlist.xml").read_bytes()
    require(proof["netlist_sha256"] == sha256(raw_netlist), "Rev1 netlist hash differs from the release")
    netlist = ET.fromstring(raw_netlist)
    require(netlist.findtext("design/source") == relative_source and
            netlist.findtext("design/tool") == proof["tool"],
            "Rev1 netlist source or exporter differs from the release")
    title_blocks = netlist.findall("design/sheet/title_block")
    require(len(title_blocks) == len(sheets) and
            {block.findtext("source") for block in title_blocks} == {sheet.name for sheet in sheets},
            "Rev1 netlist sheet set differs from the project")

    board_title = re.search(
        r"(?ms)^\t\(title_block\n(.*?)^\t\)", board.read_text(encoding="utf-8")
    )
    require(board_title is not None, "Rev1 board is missing its title block")
    metadata = dict(re.findall(r'\((rev|date) "([^"]+)"\)', board_title[1]))
    status = "First article only. Physical qualification pending."
    require(metadata.keys() == {"rev", "date"} and all(
        all(block.findtext(key) == value for key, value in metadata.items()) and
        block.find(f"comment[@number='1'][@value='{status}']") is not None
        for block in title_blocks
    ), "Rev1 schematic title blocks disagree with the board or the first-article status")


def check_board(source, fabrication, prefix, gerber_zip, exam_pose):
    native = source.read_bytes()
    source_hash = sha256(native)
    text = native.decode("utf-8").replace("\r\n", "\n")
    copper = re.findall(r'(?m)^\t\t\(\d+ "([^"]+\.Cu)" \w+\)$', text)
    require(copper == ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"],
            f"Unexpected copper layers for {source}")
    footprints = re.findall(r"(?ms)^\t\(footprint [^\n]+\n(.*?)^\t\)$", text)
    layers = [re.findall(r'(?m)^\t\t\(layer "([^"]+)"\)$', footprint)
              for footprint in footprints]
    require(layers and all(layer == ["F.Cu"] for layer in layers),
            f"Footprint outside F.Cu on {source}")
    rule = source.with_suffix(".kicad_dru").read_text(encoding="utf-8")
    require(re.search(
        r'\(rule "Front-side assembly"\s+\(layer B\.Cu\)\s+\(constraint disallow footprint\)\s*\)',
        rule,
    ), f"Missing front-side assembly rule on {source}")

    check = fabrication / "check"
    counts = load_json(check / "release-counts.json")
    delta = load_json(check / "placement-delta.json")
    require(counts["pcb_sha256"] == delta["pcb_sha256"] == source_hash and
            (check / "board-sha256.txt").read_text().split()[0] == source_hash,
            f"Fabrication package uses a different PCB than {source}")
    require(delta["front_footprints"] == len(layers) and delta["rear_footprints"] == 0 and
            counts["copper_layers"] == delta["copper_layers"] == len(copper),
            f"Footprint count or stack differs from {source}")
    margin = load_json(check / "manufacturability.json")
    require(margin["pcb_sha256"] == source_hash and
            margin["fit_fingerprint_sha256"] == board_fit_fingerprint(native),
            f"Fabrication margin or fit proof uses a different PCB than {source}")
    sweeps = {result["trace_width_percent"]: result for result in margin["width_screen"]}
    require(set(sweeps) == {75, 120} and all(
        row["unconnected"] == row["shorts"] == 0 for row in sweeps.values()
    ), f"Trace-width screen failed for {source}")
    drc = load_json(check / "drc.json")
    require(not any(drc[key] for key in ("violations", "unconnected_items", "schematic_parity")),
            f"DRC or connectivity check failed for {source}")
    erc = load_json(check / "erc.json")
    require(not any(sheet["violations"] for sheet in erc["sheets"]), f"ERC failed for {source}")

    require(check_ipc356(check / "popcalc.ipc356") == margin["tested_d356_records"],
            f"IPC-D-356 test record count differs from the release for {source}")

    assembly = fabrication / "assembly"
    placements = load_csv(assembly / f"{prefix}-cpl-jlcpcb.csv")
    bom = load_csv(assembly / f"{prefix}-bom-jlcpcb.csv")
    consignment = load_csv(assembly / f"{prefix}-consignment.csv")
    require(len(bom) == counts["BOM_lines"], "BOM line count differs from the release")
    footprint_refs = {item["Designator"] for item in placements}
    bom_refs = [ref.strip() for item in bom for ref in item["Designator"].split(",")]
    missing = {ref.strip() for item in bom if not item["LCSC Part #"]
               for ref in item["Designator"].split(",")}
    consigned = {ref.strip() for item in consignment for ref in item["Designators"].split(",")}
    require(len(placements) == len(footprint_refs) == len(bom_refs) ==
            counts["placements"] == counts["top"] and counts["bottom"] == 0,
            "Missing or duplicate PCB assembly reference")
    require(set(bom_refs) == footprint_refs and not (set(counts["manual"]) & footprint_refs),
            "BOM and CPL disagree")
    require(missing == consigned and len(missing) == counts["without_catalog_code"],
            "BOM and consignment list disagree")
    require(all(row["Quantity"] == str(len(row["Designator"].split(","))) for row in bom),
            "BOM line quantity differs from its placement count")
    part_fields = ("Footprint", "LCSC Part #", "Manufacturer Part Number")
    bom_parts = {
        ref.strip(): tuple(row[field] for field in part_fields)
        for row in bom for ref in row["Designator"].split(",")
    }
    sourcing = load_csv(assembly / f"{prefix}-sourcing.csv")
    sourced_parts = {
        row["Designator"]: tuple(row[field] for field in part_fields)
        for row in sourcing
    }
    require(len(sourcing) == len(sourced_parts) and bom_parts == sourced_parts,
            "BOM and sourcing disagree on footprint or part")
    require(all(bom_parts[ref][1:] == ("C109040", "GRM21BC71E106KE11L") for ref in ("C10", "C11")),
            "Rev1 regulator input capacitor selection differs from the released E11 X7S part")
    require(all(item["Layer"] == "Top" for item in placements), "CPL contains a rear placement")

    native_rows = load_csv(assembly / "kicad-placement.csv")
    native_placements = {row["Ref"]: row for row in native_rows}
    require(len(native_rows) == len(native_placements) and
            footprint_refs <= native_placements.keys() and
            native_placements.keys() - footprint_refs <= set(counts["manual"]),
            "KiCad placement export and CPL use different references")
    for item in placements:
        row = native_placements[item["Designator"]]
        require(row["Side"] == "top" and all(
            float(item[a]) == float(row[b])
            for a, b in (("Mid X", "PosX"), ("Mid Y", "PosY"), ("Rotation", "Rot"))
        ), f"Machine pose differs for {row['Ref']}")

    def pose(designator):
        item = next(item for item in placements if item["Designator"] == designator)
        return float(item["Mid X"]), -float(item["Mid Y"]), float(item["Rotation"])

    require(pose("J2") == (61.88, 86.1, 0), "J2 pose differs from the battery cable path")
    led_x, led_y, led_angle = pose("D50")
    require((led_x, led_y, led_angle) == exam_pose, "D50 location or polarity changed")

    gerbers = list((fabrication / "gerbers").glob("*"))
    drills = list((fabrication / "drill").glob("*.drl"))
    expected = {path.name: path for path in gerbers + drills}
    require(not (assembly / "back.pdf").exists() and
            {name for name in expected if "Paste" in name} == {"popcalc-F_Paste.gtp"},
            "Assembly package requires one stencil on the front")
    with ZipFile(gerber_zip) as archive:
        require(archive.testzip() is None and set(archive.namelist()) == expected.keys(),
                f"Invalid Gerber archive {gerber_zip}")
        for name, path in expected.items():
            require(path.read_bytes() == archive.read(name), f"Stale Gerber export {name}")
    return counts["placements"], len(consigned), source_hash, (led_x, led_y), margin["fit_source_pcb_sha256"]


def check_archived_thin(package):
    checks = package / "check"
    counts = load_json(checks / "release-counts.json")
    margin = load_json(checks / "manufacturability.json")
    archived_hash = counts["pcb_sha256"]
    require(margin["pcb_sha256"] == archived_hash and
            load_json(checks / "placement-delta.json")["pcb_sha256"] == archived_hash and
            (checks / "board-sha256.txt").read_text().split()[0] == archived_hash,
            "Archived thin artwork and fit evidence use different revisions")
    check_ipc356(checks / "popcalc.ipc356")

    assembly = package / "assembly"
    placements = load_csv(assembly / "popcalc-thin-cpl-jlcpcb.csv")
    require(len(placements) == counts["top"] == counts["placements"] and
            counts["bottom"] == 0 and all(item["Layer"] == "Top" for item in placements),
            "Archived thin CPL does not match its recorded assembly")
    exam_led = next(item for item in placements if item["Designator"] == "D50")
    led_xy = float(exam_led["Mid X"]), -float(exam_led["Mid Y"])
    require((led_xy, float(exam_led["Rotation"])) == ((96.6, 26.5), 90),
            "Archived D50 location or polarity changed")
    bom = load_csv(assembly / "popcalc-thin-bom-jlcpcb.csv")
    caps = next(item for item in bom if "C101" in item["Designator"].split(","))
    require(set(caps["Designator"].split(",")) == {"C58", "C100", "C101"} and
            caps["Manufacturer Part Number"] == "GRM188Z71A475KE15D" and
            caps["LCSC Part #"] == "C913474", "Archived thin display capacitor sourcing differs")
    return counts["placements"], archived_hash, led_xy, margin["fit_source_pcb_sha256"]


def check_case(hardware, source_hash, led_xy):
    mechanical = hardware / "mechanical"
    case = mechanical / "print-v7-exam"
    optics = load_json(case / "exam-optics-checks.json")
    require(tuple(optics["D50_kicad_center_mm"]) == led_xy, "PCB misses the case's D50 window")
    fit = optics["exact_populated_pcb_verification"]
    require(fit["source_pcb_sha256"] == source_hash, "Populated case-fit proof uses another PCB revision")
    populated = hardware / "validation/thin-redesign/fit/popcalc-thin-main-top-bar.step"
    require(fit["populated_step_sha256"] == sha256(populated.read_bytes()), "Populated PCB STEP changed")
    mesh_checks = load_json(case / "mesh-checks.json")["mesh_checks"]
    for mesh in mesh_checks:
        require(mesh["closed"] and sha256((case / mesh["file"]).read_bytes()) == mesh["sha256"],
                f"Unverified print mesh {mesh['file']}")
    slices = load_json(case / "slicer-checks.json")
    plates = slices["plate_projects"]
    require(slices["nozzle_mm"] == 0.2 and len(plates) == 12, "Expected 12 Neptune 4 projects for 0.2 mm")
    for plate in plates:
        require(not plate["slicer_warnings"], f"Slicer warnings on {plate['plate']}")
        with ZipFile(case / "orca-plates" / plate["plate"]) as archive:
            require(archive.testzip() is None and not any(name.endswith(".gcode") for name in archive.namelist()),
                    f"Expected an editable 3MF project for {plate['plate']}")
    archive_contents(mechanical / "popcalc-v7-exam-neptune4.zip", case)
    return len(mesh_checks), len(plates)


def check_fusion(hardware, source_hash, placements):
    folder = hardware / "mechanical/fusion360/V7"
    manifest = load_json(folder / "manifest.json")
    require(manifest["pcb_sha256"] == source_hash and manifest["front_placements"] == placements and
            manifest["rear_placements"] == 0, "Fusion archive references a different thin board")
    require(manifest["enclosure_parameters"] and not any(
        manifest[field] for field in ("external_model_links", "timeline_warnings",
                                      "timeline_errors", "under_constrained_sketches")
    ), "Fusion archive does not describe a healthy self-contained parametric design")
    native = manifest["native_archive_reopen"]
    require(native["reopened_native_export"] and native["cloud_version"] == manifest["cloud_version"] and
            native["sleeve_volume_change_mm3"] > 0, "Native enclosure rebuild proof is missing")
    files = manifest["files"]
    require({Path(name).suffix for name in files} == {".f3d", ".zip"} and len(files) == 2,
            "Expected a native Fusion archive and the full STEP")
    for name, details in files.items():
        item = folder / name
        require(item.stat().st_size == details["bytes"] and
                sha256(item.read_bytes()) == details["sha256"], f"Fusion archive changed: {name}")
        if "step_member" in details:
            member = details["step_member"]
            with ZipFile(item) as archive:
                require(archive.namelist() == [member] and archive.testzip() is None,
                        "Invalid STEP archive")
                require(sha256(archive.read(member)) == details["step_sha256"],
                        "Full STEP differs from the recorded Fusion export")

    validation = hardware / "validation/single-sided-20261129"
    fit = load_json(validation / "fusion-clearance.json")
    require(fit["pcb_sha256"] == source_hash and fit["saved_cloud_version"] == manifest["cloud_version"],
            "Clearance check uses another Fusion or PCB revision")
    require(len(fit["interfaces"]) == 11 and fit["wake_button_protrusion_mm"] == 1.18,
            "Expected the cross-subassembly check and wake-button measurement")
    require(not any(pair["cross_group_hits"] for pair in fit["interfaces"]
                    if "battery" in pair["interface"] or set(pair["interface"]) == {"pcb", "case"}),
            "A cross-group interference affects the converted thin PCB or battery harness")
    insertion = load_json(validation / "front-part-insertion.json")
    require(insertion["source_pcb_sha256"] == source_hash and not insertion["interferences"],
            "The front SMT placement lacks matching sleeve-insertion evidence")
    j2_access = load_json(validation / "j2-service-access.json")
    require(j2_access["source_pcb_sha256"] == source_hash and not j2_access["interferences"],
            "J2 service access lacks matching case-check evidence")
    return manifest["cloud_version"], len(manifest["enclosure_parameters"])


def check_images(firmware):
    validation = firmware / "validation"
    diagnostics = ("camera-probe", "camera-csi", "speaker-probe")
    expected_profiles = ("focus-matrix", "commissioning", "focus-qualified-clockwise-10-witness", *diagnostics)
    for profile in expected_profiles:
        path = validation / "target-images" / f"popcalc-rev3-{profile}.zip"
        archive_contents(path)
        with ZipFile(path) as archive:
            manifest = json.loads(archive.read("flasher_args.json"))
            regions = manifest["flash_files"]
            require({int(offset, 16) for offset in regions} == {0x2000, 0x8000, 0x10000},
                    f"Unexpected flash region in {profile}")
            files = {PurePosixPath(name).name: sha256(archive.read(name)) for name in regions.values()}
        if profile in diagnostics:
            proof = load_json(validation / f"{profile}-rev3.json")
            require(proof["returncode"] == 0 and proof["sha256"] == files, f"Unverified image {profile}")
        else:
            proof = load_json(validation / f"idf-rev3-{profile}.json")
            require(proof["status"] == "PASS" and proof["binary_sha256"] == files["popcalc.bin"],
                    f"Unverified image {profile}")
    return len(expected_profiles)


def check_display_flex(hardware):
    flex = hardware / "display-flex-thin"
    archive_contents(hardware / "display-flex-thin-quote.zip", flex)
    drc = load_json(flex / "routing/drc-flex.json")
    proof = load_json(flex / "routing/routing-proof.json")
    require(not drc["violations"] and not drc["unconnected_items"], "Display flex routing check failed")
    require(proof["pad_map_verified"] and proof["fold_has_no_vias"], "Flex pin map or fold check failed")
    require(all(pair["planar_skew_mm"] < 0.005 for pair in proof["pairs"].values()),
            "Display flex pair length mismatch")


def check_power_display_evidence(hardware, thin_hash, rev1_hash, thin_package, rev1_package):
    review = hardware / "validation/pcb-power-display-20261129"
    signal = load_json(review / "signal-proof.json")["boards"]
    pin_paths = load_json(review / "pin-paths.json")["boards"]
    for key, digest in (("thin", thin_hash), ("rev1", rev1_hash)):
        require(signal[key]["pcb_sha256"] == pin_paths[key]["pcb_sha256"] == digest,
                f"Power and display evidence is out of date for {key}")

    fit = load_json(review / "cap-fit.json")
    case_step = hardware / "mechanical/print-v7-exam/cad/popcalc-v7-exam-case.step"
    require(fit["source_pcb_sha256"] == thin_hash and
            fit["case_step_sha256"] == sha256(case_step.read_bytes()),
            "Capacitor clearance evidence uses another PCB or case")
    parts = fit["results"]
    require(set(parts) == {"C14", "C15", "C16", "C17"},
            "Capacitor clearance evidence is missing a moved reference")
    for ref, part in parts.items():
        require(not part["intersections"] and part["swept_sleeve_intersection_mm3"] == 0,
                f"Capacitor {ref} interferes with the case during installation")
    for package, prefix in ((thin_package, "popcalc-thin"), (rev1_package, "popcalc")):
        cpl = load_csv(package / "assembly" / f"{prefix}-cpl-jlcpcb.csv")
        for pose in cpl:
            ref = pose["Designator"]
            if ref in parts:
                part = parts[ref]
                x, y = part["kiCad_at_mm"]
                require(abs(float(pose["Mid X"]) - x) < 0.001 and
                        abs(float(pose["Mid Y"]) + y) < 0.001 and
                        (float(pose["Rotation"]) - part["rotation_deg"]) % 360 == 0,
                        f"Assembly pose differs from the verified {ref} position")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the verification summary as JSON")
    parser.add_argument("--kicad-cli", metavar="PATH",
                        help="use KiCad CLI 10.0.5 to reproduce the released Rev1 exports")
    options = parser.parse_args()
    hardware = ROOT / "hardware"
    try:
        fabrication = hardware / "fabrication"
        thin = fabrication / "thin-main-first-article"
        bench = fabrication / "rev1-20261129-single-sided"
        rev1 = hardware / "archive/rev1-bench"
        placements, consigned, pcb_hash, _, _ = check_board(
            rev1 / "popcalc.kicad_pcb", bench / "main", "popcalc", bench / "popcalc-main-gerbers.zip",
            (121.243344, 120.559269, 180),
        )
        check_rev1_schematic(rev1, bench / "main/check")
        if options.kicad_cli:
            check_rev1_exports(options.kicad_cli, rev1 / "popcalc.kicad_pcb", bench / "main")
        via_review = check_via_mask(rev1 / "popcalc.kicad_pcb", bench / "main")
        via_records = load_json(bench / "main/check/via-mask-review.json")
        require(via_records["pcb_sha256"] == pcb_hash and
                via_records["mask_and_drill_screen"] == via_review,
                "The current drill and solder-mask review is out of date")
        fill_file = bench / "main/check/via-fill.csv"
        fill_callouts = load_csv(fill_file) if fill_file.is_file() else []
        fill_positions = sorted([float(row["Gerber X mm"]), float(row["Gerber Y mm"])]
                                for row in fill_callouts)
        require(fill_positions == via_review["filled_and_capped_vias_gerber_xy_mm"],
                "The via fill and cap callout disagrees with the artwork")
        require(check_ipc356(bench / "adapter/popcalc-focus-adapter.ipc356") == 104,
                "Focus adapter IPC-D-356 test record count differs from the release")
        archive_contents(fabrication / "popcalc-rev1-20261129-single-sided-fabrication.zip", bench)
        archive_contents(fabrication / "popcalc-thin-main-first-article.zip", thin)
        thin_placements, thin_hash, led_xy, fit_hash = check_archived_thin(thin)
        check_power_display_evidence(hardware, thin_hash, pcb_hash, thin, bench / "main")
        meshes, plates = check_case(hardware, fit_hash, led_xy)
        fusion_version, fusion_parameters = check_fusion(hardware, fit_hash, thin_placements)
        image_count = check_images(ROOT / "firmware")
        archive_contents(hardware / "camera-flex-thin-quote.zip")
        check_display_flex(hardware)
    except (OSError, ValueError, KeyError, StopIteration, BadZipFile,
            ET.ParseError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"First-article check failed: {error}\n")
    summary = {"placements": placements, "quote_or_consignment": consigned,
               "print_meshes": meshes, "orca_projects": plates, "firmware_images": image_count,
               "rev1_pcb_sha256": pcb_hash, "rev1_placements": placements, "rear_placements": 0,
               "archived_thin_pcb_sha256": thin_hash, "archived_thin_placements": thin_placements,
               "thin_fit_reference_sha256": fit_hash,
               "fusion_version": fusion_version, "fusion_user_parameters": fusion_parameters,
               "unfilled_via_to_mask_mm": via_review["minimum_unfilled_drill_to_mask_mm"],
               "filled_and_capped_vias": len(fill_positions),
               "physical_tests_run": False}
    if options.kicad_cli:
        summary["rev1_exports_reproduced"] = True
    if options.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"PASS — {placements} Rev1 front placements, archived thin fit reference, "
              f"{meshes} meshes, {plates} Orca projects and {image_count} images.")
        if options.kicad_cli:
            print("PASS — Rev1 Gerbers, drills, IPC-D-356 geometry and front placements reproduced.")


if __name__ == "__main__":
    main()
