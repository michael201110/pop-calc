"""Check that the shipped pop!calc first-article files agree with each other."""

import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile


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


def archive_contents(path, folder=None):
    checksum = path.with_suffix(".zip.sha256").read_text().split()[0]
    require(sha256(path.read_bytes()) == checksum, f"Checksum mismatch for {path.name}")
    with ZipFile(path) as archive:
        require(archive.testzip() is None, f"Corrupt archive {path.name}")
        members = {item.filename for item in archive.infolist() if not item.is_dir()}
        if folder:
            sources = {f"{folder.name}/{item.relative_to(folder).as_posix()}": item
                       for item in folder.rglob("*") if item.is_file()}
            require(members == sources.keys(), f"File list differs for {path.name}")
            for name, item in sources.items():
                require(archive.read(name) == item.read_bytes(), f"Stale packaged file {name}")
    return len(members)


def check_board(hardware):
    releases = hardware / "fabrication"
    fabrication = releases / "thin-main-first-article"
    source = hardware / "validation/thin-redesign/pcb/popcalc.kicad_pcb"
    source_hash = sha256(source.read_bytes())
    counts = load_json(fabrication / "check/release-counts.json")
    require(counts["pcb_sha256"] == source_hash, "Fabrication package uses a different thin PCB")
    drc = load_json(fabrication / "check/drc.json")
    erc = load_json(fabrication / "check/erc.json")
    require(not any(drc[key] for key in ("violations", "unconnected_items", "schematic_parity")),
            "Thin PCB DRC or connectivity check failed")
    require(not any(sheet["violations"] for sheet in erc["sheets"]), "Thin schematic ERC failed")

    assembly = fabrication / "assembly"
    placements = load_csv(assembly / "popcalc-thin-cpl-jlcpcb.csv")
    bom = load_csv(assembly / "popcalc-thin-bom-jlcpcb.csv")
    consignment = load_csv(assembly / "popcalc-thin-consignment.csv")
    footprint_refs = {item["Designator"] for item in placements}
    bom_refs = [ref.strip() for item in bom for ref in item["Designator"].split(",")]
    missing = {ref.strip() for item in bom if not item["LCSC Part #"]
               for ref in item["Designator"].split(",")}
    consigned = {ref.strip() for item in consignment for ref in item["Designators"].split(",")}
    require(len(placements) == len(footprint_refs) == len(bom_refs) == counts["placements"],
            "Missing or duplicate PCB assembly reference")
    require(set(bom_refs) == footprint_refs and "J60" not in footprint_refs, "BOM and CPL disagree")
    require(missing == consigned and len(missing) == counts["without_catalog_code"],
            "BOM and consignment list disagree")
    led = next(item for item in placements if item["Designator"] == "D50")
    require(led["Layer"] == "Top" and float(led["Rotation"]) == 90, "D50 polarity changed")
    archive_contents(releases / "popcalc-thin-main-first-article.zip", fabrication)
    return counts["placements"], len(consigned), source_hash, (float(led["Mid X"]), -float(led["Mid Y"]))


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the verification summary as JSON")
    options = parser.parse_args()
    hardware = ROOT / "hardware"
    try:
        placements, consigned, pcb_hash, led_xy = check_board(hardware)
        meshes, plates = check_case(hardware, pcb_hash, led_xy)
        image_count = check_images(ROOT / "firmware")
        archive_contents(hardware / "camera-flex-thin-quote.zip")
        check_display_flex(hardware)
    except (OSError, ValueError, KeyError, StopIteration, BadZipFile) as error:
        parser.exit(1, f"First-article check failed: {error}\n")
    summary = {"placements": placements, "quote_or_consignment": consigned,
               "print_meshes": meshes, "orca_projects": plates, "firmware_images": image_count,
               "thin_pcb_sha256": pcb_hash, "physical_tests_run": False}
    if options.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"PASS — {placements} placements, {meshes} meshes, {plates} Orca projects and {image_count} images.")


if __name__ == "__main__":
    main()
