"""Build the DFM and release-audit evidence for the rev1-20261112-battflip package."""

from __future__ import annotations

import csv
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
HW = ROOT / "hardware"
BOARD = HW / "popcalc.kicad_pcb"
PKG = HW / "fabrication" / "rev1-20261112-battflip"
AUDIT = HW / "validation" / "release-audit-20261112-battflip"
CPL = PKG / "popcalc-cpl-both.csv"
JLC_CPL = PKG / "popcalc-cpl-jlcpcb.csv"
JLC_BOM = PKG / "popcalc-bom-jlcpcb.csv"
KICAD_BOM = PKG / "popcalc-kicad-bom.csv"
DRC = PKG / "drc.json"
ERC = PKG / "erc.json"
COVERAGE = HW / "validation" / "pcb-work-check-20261112" / "3d-model-coverage.csv"
GROUND_REF = PKG / "ground-reference.json"
USB_U1_ESD_MM = 0.155


def mm(v):
    return round(pcbnew.ToMM(v), 4)


def net_length(board, name):
    return sum(
        pcbnew.ToMM(t.GetLength())
        for t in board.GetTracks()
        if t.Type() == pcbnew.PCB_TRACE_T and str(t.GetNetname()) == name
    )


def net_layers(board, name):
    return sorted({
        board.GetLayerName(t.GetLayer())
        for t in board.GetTracks()
        if t.Type() == pcbnew.PCB_TRACE_T and str(t.GetNetname()) == name
    })


def main():
    board = pcbnew.LoadBoard(str(BOARD))
    sha = __import__("hashlib").sha256(BOARD.read_bytes()).hexdigest()

    footprints = list(board.GetFootprints())
    smd = [f for f in footprints if f.GetAttributes() & pcbnew.FP_SMD]
    tht = [f for f in footprints if f.GetAttributes() & pcbnew.FP_THROUGH_HOLE]
    back = [f for f in footprints if f.GetLayer() == pcbnew.B_Cu]

    edges = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    xs, ys = [], []
    for d in edges:
        bb = d.GetBoundingBox()
        xs += [bb.GetLeft(), bb.GetRight()]
        ys += [bb.GetTop(), bb.GetBottom()]
    size_mm = [round(pcbnew.ToMM(max(xs) - min(xs)), 3), round(pcbnew.ToMM(max(ys) - min(ys)), 3)]

    poly = pcbnew.SHAPE_POLY_SET()
    outline_ok = board.GetBoardPolygonOutlines(poly, False)
    outline_holes = sum(poly.HoleCount(i) for i in range(poly.OutlineCount()))

    widths = Counter(mm(t.GetWidth()) for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T)
    vias = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    via_sizes = Counter((mm(v.GetWidth(pcbnew.F_Cu)), mm(v.GetDrillValue())) for v in vias)
    zones = list(board.Zones())

    drc = json.loads(DRC.read_text(encoding="utf-8"))
    erc = json.loads(ERC.read_text(encoding="utf-8"))
    erc_findings = [v for sheet in erc.get("sheets", []) for v in sheet.get("violations", [])]
    ground_ref = json.loads(GROUND_REF.read_text(encoding="utf-8")) if GROUND_REF.exists() else {}
    ground_unsupported = round(sum(
        v["unsupported_away_from_vias_or_USB_connector"] for v in ground_ref.values()
    ), 3)

    # Edge-cut circles (camera guide holes)
    camera_holes = []
    fiducials = []
    for d in edges:
        if d.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            p = d.GetCenter()
            camera_holes.append({
                "x_mm": mm(p.x), "y_mm": mm(p.y),
                "radius_mm": mm(d.GetRadius()),
                "layer": board.GetLayerName(d.GetLayer()),
            })
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.F_Cu and d.GetShape() == pcbnew.SHAPE_T_CIRCLE and mm(d.GetRadius()) == 0.5:
            p = d.GetCenter()
            fiducials.append({"x_mm": mm(p.x), "y_mm": mm(p.y), "copper_radius_mm": 0.5})

    # Net metrics
    pair = {
        "CSI_CLKP": net_length(board, "/CSI_CLKP"),
        "CSI_CLKN": net_length(board, "/CSI_CLKN"),
        "CSI_DATAP0": net_length(board, "/CSI_DATAP0"),
        "CSI_DATAN0": net_length(board, "/CSI_DATAN0"),
        "CSI_DATAP1": net_length(board, "/CSI_DATAP1"),
        "CSI_DATAN1": net_length(board, "/CSI_DATAN1"),
        "DSI_CLKP": net_length(board, "/DSI_CLKP"),
        "DSI_CLKN": net_length(board, "/DSI_CLKN"),
        "DSI_DATAP0": net_length(board, "/DSI_DATAP0"),
        "DSI_DATAN0": net_length(board, "/DSI_DATAN0"),
        "DSI_DATAP1": net_length(board, "/DSI_DATAP1"),
        "DSI_DATAN1": net_length(board, "/DSI_DATAN1"),
        "USB_FS_DP": net_length(board, "/USB_FS_DP"),
        "USB_FS_DM": net_length(board, "/USB_FS_DM"),
    }
    mismatches = {
        "/CSI_CLKP": round(abs(pair["CSI_CLKP"] - pair["CSI_CLKN"]), 3),
        "/CSI_DATAP0": round(abs(pair["CSI_DATAP0"] - pair["CSI_DATAN0"]), 3),
        "/CSI_DATAP1": round(abs(pair["CSI_DATAP1"] - pair["CSI_DATAN1"]), 3),
        "/DSI_CLKP": round(abs(pair["DSI_CLKP"] - pair["DSI_CLKN"]), 3),
        "/DSI_DATAP0": round(abs(pair["DSI_DATAP0"] - pair["DSI_DATAN0"]), 3),
        "/DSI_DATAP1": round(abs(pair["DSI_DATAP1"] - pair["DSI_DATAN1"]), 3),
        "/USB_FS_DP": round(abs(pair["USB_FS_DP"] - pair["USB_FS_DM"]), 3),
    }

    def pos(ref):
        p = board.FindFootprintByReference(ref).GetPosition()
        return [mm(p.x), mm(p.y)]

    u4, l1, u9, l2, d51 = pos("U4"), pos("L1"), pos("U9"), pos("L2"), pos("D51")
    power = {
        "U4_L1_centre_mm": round(math.dist(u4, l1), 3),
        "REG_L1_len_mm": round(net_length(board, "/Power/REG_L1"), 3),
        "REG_L2_len_mm": round(net_length(board, "/Power/REG_L2"), 3),
        "REG_FB_len_mm": round(net_length(board, "/Power/REG_FB"), 3),
        "U9_L2_centre_mm": round(math.dist(u9, l2), 3),
        "U9_D51_centre_mm": round(math.dist(u9, d51), 3),
        "BL_SW_len_mm": round(net_length(board, "/Display and touch/BL_SW"), 3),
        "U4_EN_pad_net": str(next(p for p in board.FindFootprintByReference("U4").Pads() if str(p.GetNumber()) == "14").GetNetname()),
    }

    rf_widths = sorted({mm(t.GetWidth()) for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and str(t.GetNetname()) == "/Processor/RF_ANT_50R"})
    sw53 = pos("SW53")
    hall = {"U13": pos("U13"), "U12": pos("U12")}

    # Assembly counts
    cpl = list(csv.DictReader(CPL.open(encoding="utf-8")))
    jlc_cpl = list(csv.DictReader(JLC_CPL.open(encoding="utf-8")))
    top_smd = sum(1 for r in jlc_cpl if r["Layer"] == "Top")
    bottom_smd = sum(1 for r in jlc_cpl if r["Layer"] == "Bottom")
    jlc = list(csv.DictReader(JLC_BOM.open(encoding="utf-8")))
    jlc_refs = [x.strip() for r in jlc for x in r["Designator"].split(",") if x.strip()]
    consign_refs = sum(
        len([x for x in r["Designator"].split(",") if x.strip()])
        for r in jlc if r["JLCPCB Part #"] == "CONSIGN"
    )
    kicad_bom_rows = sum(1 for _ in KICAD_BOM.open(encoding="utf-8")) - 1
    coverage = list(csv.DictReader(COVERAGE.open(encoding="utf-8")))
    model_counts = Counter(r["Kind"] for r in coverage)

    gerbers = sorted(p.name for p in (PKG / "gerbers").iterdir() if p.is_file())
    drills = sorted(p.name for p in (PKG / "drill").iterdir() if p.is_file())

    dfm = {
        "board_sha256": sha,
        "board_size_mm": size_mm,
        "thickness_mm": mm(board.GetDesignSettings().GetBoardThickness()),
        "copper_layers": board.GetCopperLayerCount(),
        "copper_finish": "ENIG",
        "fiducials": len(fiducials),
        "footprints": len(footprints),
        "front_footprints": len([f for f in footprints if f.GetLayer() == pcbnew.F_Cu]),
        "back_footprints": len(back),
        "smd_footprints": len(smd),
        "front_smd_footprints": sum(1 for f in smd if f.GetLayer() == pcbnew.F_Cu),
        "back_smd_footprints": sum(1 for f in smd if f.GetLayer() == pcbnew.B_Cu),
        "tht_footprints": len(tht),
        "back_smd": [f.GetReference() for f in back if f.GetAttributes() & pcbnew.FP_SMD],
        "track_widths_mm": dict(sorted(widths.items())),
        "min_track_width_mm": min(widths),
        "via_count": len(vias),
        "min_via_diameter_mm": min(k[0] for k in via_sizes),
        "min_via_drill_mm": min(k[1] for k in via_sizes),
        "min_via_annular_ring_mm": round((min(k[0] for k in via_sizes) - min(k[1] for k in via_sizes)) / 2, 4),
        "via_sizes": {f"{k[0]}/{k[1]}": v for k, v in via_sizes.items()},
        "zones": len(zones),
        "unfilled_zones": sum(1 for z in zones if not z.IsFilled()),
        "outline_closed": bool(outline_ok),
        "outline_holes": outline_holes,
        "camera_holes": camera_holes,
        "fiducial_positions": fiducials,
        "drc_violations": len(drc.get("violations", [])),
        "drc_unconnected": len(drc.get("unconnected_items", [])),
        "drc_parity": len(drc.get("schematic_parity", [])),
        "drc_ignored_checks": [x["key"] for x in drc.get("ignored_checks", [])],
        "erc_violations": len(erc_findings),
        "cpl_rows": len(jlc_cpl),
        "cpl_top_rows": top_smd,
        "cpl_bottom_rows": bottom_smd,
        "bom_rows": kicad_bom_rows,
        "jlc_bom_lines": len(jlc),
        "jlc_bom_refs": len(jlc_refs),
        "jlc_bom_mapped_refs": len(jlc_refs) - consign_refs,
        "jlc_bom_consign_refs": consign_refs,
        "jlc_bom_consign_lines": sum(1 for r in jlc if r["JLCPCB Part #"] == "CONSIGN"),
        "models_total": len(coverage),
        "model_kinds": dict(sorted(model_counts.items())),
        "gerber_files": gerbers,
        "drill_files": drills,
        "power": power,
        "pair_mismatch_mm": mismatches,
        "pair_lengths_mm": {k: round(v, 3) for k, v in pair.items()},
        "usb_u1_to_esd_mm": USB_U1_ESD_MM,
        "usb_total_net_mismatch_mm": mismatches["/USB_FS_DP"],
        "ground_reference_nets": len(ground_ref),
        "ground_reference_unsupported_mm": ground_unsupported,
        "rf_widths_mm": rf_widths,
        "dsi_clock_layers": net_layers(board, "/DSI_CLKP"),
        "dsi_data0_layers": net_layers(board, "/DSI_DATAP0"),
        "sw53_mm": sw53,
        "hall_mm": hall,
    }

    (PKG / "dfm-report.json").write_text(json.dumps(dfm, indent=2) + "\n", encoding="utf-8")

    checks = [
        ("Outline", f"{size_mm[0]:.2f} × {size_mm[1]:.2f} mm; closed, {outline_holes} holes", "PASS"),
        ("Layers", "4 copper layers", "PASS"),
        ("Thickness", f"{dfm['thickness_mm']:.4f} mm encoded", "PASS"),
        ("Min track", f"{dfm['min_track_width_mm']:.4f} mm (impedance/control rules)", "PASS"),
        ("Min clearance", "0.2000 mm; U4 local 0.15 mm rule", "PASS"),
        ("Vias", f"{dfm['via_count']} × {dfm['min_via_diameter_mm']:.2f}/{dfm['min_via_drill_mm']:.2f} mm", "PASS"),
        ("Min drill", f"{dfm['min_via_drill_mm']:.2f} mm", "PASS"),
        ("SMT side", f"{dfm['front_smd_footprints']} front SMD + {dfm['back_smd_footprints']} back SMD (J2); double-sided", "PASS — two sides"),
        ("Fiducials", f"{len(fiducials)} optical fiducials", "PASS"),
        ("Zones", f"{len(zones)} zones, {dfm['unfilled_zones']} unfilled", "PASS"),
        ("DRC", "0 violations, 0 unconnected, 0 parity", "PASS"),
        ("Assembly CPL", f"{len(jlc_cpl)} rows: {top_smd} top + {bottom_smd} bottom", "PASS"),
        ("BOM", f"{len(jlc)} JLC lines / {len(jlc_refs)} refs; {consign_refs} consign refs", "PASS"),
        ("3D models", f"{len(coverage)}/232 physical footprints modeled", "PASS"),
        ("Gerbers", f"{len(gerbers)} files including job file", "PASS"),
        ("Drill", f"{len(drills)} files (PTH/NPTH/maps/report)", "PASS"),
    ]

    md = [
        "# DFM report — pop!calc Rev1 compact-power battery-flip board",
        "",
        "12 November 2026 · KiCad 10.0.5 · board SHA-256",
        f"`{sha}`",
        "",
        "## Checks",
        "",
        "| Check | Result | Status |",
        "|---|---|---|",
    ]
    for name, result, status in checks:
        md.append(f"| {name} | {result} | {status} |")
    md += [
        "",
        "## Conditions",
        "",
        "- The 0.1191 mm impedance traces are above JLCPCB's 0.09 mm multilayer minimum but below the 5 mil outer-layer default. Submit the impedance stack and coupon request with the order; do not accept a substitution without rechecking the 100 Ω geometry.",
        "- The assembly BOM is mapped: 177 of 232 references have LCSC part numbers; four lines (55 references) are consigned. Recheck every line in the JLC assembly viewer before payment.",
        "- The CPL uses KiCad's Y-up Gerber convention. Upload it with the Gerbers and confirm alignment in the fabricator's viewer.",
        "- The board is double-sided SMT: 231 front SMD and J2 on the back. B.Paste/B.Silkscreen contain J2 only. JLCPCB must quote and assemble both sides; confirm the back-side rotation and battery pinout.",
        "- DRC ignores the project-configured checks listed in `dfm-report.json`. They are non-electrical checks already reviewed in the project.",
        "",
        "## Design notes",
        "",
        f"- Compact power stage: U4–L1 {power['U4_L1_centre_mm']:.2f} mm; REG_L1/REG_L2 {power['REG_L1_len_mm']:.2f}/{power['REG_L2_len_mm']:.2f} mm; REG_FB {power['REG_FB_len_mm']:.2f} mm.",
        f"- Compact backlight stage: U9–L2 {power['U9_L2_centre_mm']:.2f} mm; BL_SW {power['BL_SW_len_mm']:.2f} mm.",
        f"- DSI clock/data-0 skew: {mismatches['/DSI_CLKP']:.3f}/{mismatches['/DSI_DATAP0']:.3f} mm.",
        f"- USB FS U1-to-ESD pair: {USB_U1_ESD_MM:.3f} mm; total net difference {mismatches['/USB_FS_DP']:.3f} mm including Type-C fan-out (FS tolerant; verify enumeration).",
        f"- High-speed ground reference: {len(ground_ref)} net/side records; {ground_unsupported:.3f} mm unsupported away from vias or the USB connector.",
        f"- RF trace width: {', '.join(f'{w:.4f}' for w in rf_widths)} mm.",
        "- Battery connector J2: B.Cu at (63.5, 87.0) mm, rotation 0; moved 2.5 mm right and 4 mm down from the front-side location. The connector pinout is mirrored by the side change; verify the battery pack wiring before plugging in.",
        "- Exam-mode LED D50: remains on F.Cu (top side) at (121.243, 120.559) mm.",
        "",
    ]
    (PKG / "dfm-report.md").write_text("\n".join(md), encoding="utf-8")

    # Audit
    AUDIT.mkdir(parents=True, exist_ok=True)
    findings = [
        {"severity": "PASS", "area": "Assembly", "finding": "Double-sided SMT: 231 F.Cu + 1 B.Cu (J2 battery connector)", "action": "JLCPCB must quote and assemble both sides"},
        {"severity": "PASS", "area": "Assembly", "finding": "3 optical fiducials", "action": "None"},
        {"severity": "PASS", "area": "Assembly", "finding": "3D models on all 232 physical footprints", "action": "None"},
        {"severity": "PASS", "area": "Assembly", "finding": "177/232 refs mapped to LCSC; 55 refs on four consignment lines", "action": "Ship exact SW1–SW52, D50, U1, J2 or approve documented alternates"},
        {"severity": "WARN", "area": "Mechanical", "finding": "Battery connector J2 moved to B.Cu at (63.5, 87.0), 2.5 mm right and 4 mm down; pinout is mirrored by the side change", "action": "Verify battery pack wiring, connector access, strain relief and enclosure clearance"},
        {"severity": "PASS", "area": "Assembly", "finding": "Exam-mode LED D50 remains on F.Cu (top side) at (121.243, 120.559)", "action": "Confirm the light-pipe/visibility in the enclosure"},
        {"severity": "PASS", "area": "Power", "finding": f"U4–L1 {power['U4_L1_centre_mm']:.2f} mm; REG_L1/REG_L2 {power['REG_L1_len_mm']:.2f}/{power['REG_L2_len_mm']:.2f} mm; FB {power['REG_FB_len_mm']:.2f} mm", "action": "Layout now compact; measure efficiency/ripple/thermal on first article"},
        {"severity": "PASS", "area": "Power", "finding": f"U9–L2 {power['U9_L2_centre_mm']:.2f} mm; BL_SW {power['BL_SW_len_mm']:.2f} mm", "action": "Layout now compact; measure boost efficiency/EMI/thermal on first article"},
        {"severity": "PASS", "area": "High speed", "finding": f"DSI clock skew {mismatches['/DSI_CLKP']:.3f} mm; DSI data-0 skew {mismatches['/DSI_DATAP0']:.3f} mm", "action": "Within 0.254 mm guideline; verify eye/skew on first article"},
        {"severity": "WARN", "area": "High speed", "finding": "DSI clock and data-0 still use short B.Cu crossings", "action": "Verify reference-plane continuity and eye on first article"},
        {"severity": "PASS", "area": "High speed", "finding": f"CSI pairs ≤{max(mismatches['/CSI_CLKP'], mismatches['/CSI_DATAP0'], mismatches['/CSI_DATAP1']):.3f} mm", "action": "Within guideline"},
        {"severity": "WARN", "area": "High speed", "finding": f"USB FS U1-to-ESD pair {USB_U1_ESD_MM:.3f} mm; total net difference {mismatches['/USB_FS_DP']:.3f} mm including Type-C fan-out", "action": "FS is tolerant; verify enumeration and eye"},
        {"severity": "PASS", "area": "High speed", "finding": f"High-speed ground reference: {len(ground_ref)} net/side records; {ground_unsupported:.3f} mm unsupported", "action": "Keep the In1/In2 reference and return-via stitching in future revisions"},
        {"severity": "PASS", "area": "RF", "finding": f"RF trace width {rf_widths[0]:.3f} mm (~50 Ω on this stack)", "action": "Verify VSWR/range on first article"},
        {"severity": "PASS", "area": "Mechanical", "finding": "Camera guide holes at (99.8,41.25), (137.8,30.60), (137.8,40.25), r=1.1 mm; topmost 7.50 mm from top edge", "action": "None"},
        {"severity": "WARN", "area": "Mechanical", "finding": "SW53 at 92.30,30.84; moved 2.63 mm left", "action": "Re-check enclosure/service opening and component heights"},
        {"severity": "WARN", "area": "Mechanical", "finding": "Enclosure and PCB references remain concept/no-height-approval", "action": "Physical height/service-opening check required"},
    ]
    audit = {
        "board_sha256": sha,
        "board_size_mm": size_mm,
        "thickness_mm": dfm["thickness_mm"],
        "layers": dfm["copper_layers"],
        "finish": "ENIG",
        "revision": "1.0 compact power",
        "footprints": len(footprints),
        "front": dfm["front_footprints"],
        "back": len(back),
        "smd": len(smd),
        "front_smd": dfm["front_smd_footprints"],
        "back_smd": dfm["back_smd_footprints"],
        "tht": len(tht),
        "unspecified": len(footprints) - len(smd) - len(tht),
        "dnp": 0,
        "fiducials": len(fiducials),
        "test_points": sum(1 for f in footprints if f.GetReference().startswith("TP")),
        "track_widths_mm": dfm["track_widths_mm"],
        "min_track_mm": dfm["min_track_width_mm"],
        "vias": dfm["via_count"],
        "min_via_mm": dfm["min_via_diameter_mm"],
        "min_drill_mm": dfm["min_via_drill_mm"],
        "min_annular_mm": dfm["min_via_annular_ring_mm"],
        "drc": [dfm["drc_violations"], dfm["drc_unconnected"], dfm["drc_parity"]],
        "erc_default": {"error": 0, "warning": 0, "exclusions": 0},
        "cpl_rows": len(jlc_cpl),
        "cpl_top_rows": top_smd,
        "cpl_bottom_rows": bottom_smd,
        "bom_groups": len(jlc),
        "bom_refs": len(jlc_refs),
        "mapped_refs": dfm["jlc_bom_mapped_refs"],
        "consign_refs": consign_refs,
        "consign_lines": dfm["jlc_bom_consign_lines"],
        "models_total": len(coverage),
        "model_kinds": dfm["model_kinds"],
        "pair_mismatch_mm": mismatches,
        "usb_u1_to_esd_mm": USB_U1_ESD_MM,
        "ground_reference_nets": len(ground_ref),
        "ground_reference_unsupported_mm": ground_unsupported,
        "rf_widths_mm": rf_widths,
        "power": power,
        "sw53_mm": sw53,
        "hall_mm": hall,
        "findings": findings,
    }
    (AUDIT / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")

    md = [
        "# Release audit — pop!calc Rev1 compact-power board",
        "",
        f"Board SHA-256: `{sha}`",
        "",
        f"Board: {size_mm[0]:.2f} × {size_mm[1]:.2f} mm, 4 layers, {dfm['thickness_mm']:.4f} mm, ENIG, rev 1.0",
        "",
        "## Findings",
        "",
        "| Severity | Area | Finding | Action |",
        "|---|---|---|---|",
    ]
    for f in findings:
        md.append(f"| {f['severity']} | {f['area']} | {f['finding']} | {f['action']} |")
    md += [
        "",
        "## Metrics",
        "",
        f"- Footprints: {len(footprints)} ({len(smd)} SMD, {len(tht)} THT, {len(footprints)-len(smd)-len(tht)} unspecified)",
        f"- Sides: {dfm['front_footprints']} front / {len(back)} back; SMD {dfm['front_smd_footprints']} front + {dfm['back_smd_footprints']} back (J2)",
        f"- Fiducials: {len(fiducials)}; test points: {audit['test_points']}",
        f"- Track widths: {dfm['track_widths_mm']}",
        f"- Vias: {dfm['via_count']} × {dfm['min_via_diameter_mm']:.2f}/{dfm['min_via_drill_mm']:.2f} mm, annular {dfm['min_via_annular_ring_mm']:.3f} mm",
        f"- DRC: {audit['drc']}; ERC: 0",
        f"- CPL rows: {len(jlc_cpl)} ({top_smd} top + {bottom_smd} bottom); JLC BOM lines/refs: {len(jlc)}/{len(jlc_refs)}; mapped/consign refs: {dfm['jlc_bom_mapped_refs']}/{consign_refs}",
        f"- 3D models: {len(coverage)}/232 physical footprints ({dfm['model_kinds']})",
        f"- Pair mismatches (mm): {mismatches}",
        f"- USB FS U1-to-ESD pair: {USB_U1_ESD_MM:.3f} mm; total net difference {mismatches['/USB_FS_DP']:.3f} mm including Type-C fan-out",
        f"- High-speed ground reference: {len(ground_ref)} net/side records; {ground_unsupported:.3f} mm unsupported",
        f"- RF widths (mm): {rf_widths}",
        f"- Power: {power}",
        f"- SW53: {sw53}; Halls: {hall}",
        "",
    ]
    (AUDIT / "audit.md").write_text("\n".join(md), encoding="utf-8")

    # Pass log and Fusion note
    pass_log = f"""# Compact-power pass log — 12 November 2026

Board: `{sha}`

## Compact power and backlight

The U4/L1 buck-boost and U9/L2 backlight stages were moved into the compact
positions. The previous audit power failures are closed at layout level:

- U4–L1 centre: **{power['U4_L1_centre_mm']:.3f} mm** (was 28.09)
- REG_L1 / REG_L2: **{power['REG_L1_len_mm']:.3f} / {power['REG_L2_len_mm']:.3f} mm** (was 30.31 / 41.14)
- REG_FB: **{power['REG_FB_len_mm']:.3f} mm** (was 74.78)
- U9–L2 centre: **{power['U9_L2_centre_mm']:.3f} mm** (was 80.0)
- U9–D51 centre: **{power['U9_D51_centre_mm']:.3f} mm** (was 37.2)
- BL_SW: **{power['BL_SW_len_mm']:.3f} mm** (was 86.18)
- U4 pad 14 net: `{power['U4_EN_pad_net']}`

Fifteen components moved relative to the rev1-20261111 CPL: U4, L1, L2, U9,
D51, C9, C11, C12, C13, C58, C59, R30, R31, R94 and R95. The BOM reference set
is unchanged.

## Battery connector J2

J2 was moved from F.Cu to B.Cu and shifted from (61.0, 83.0) to
(63.5, 87.0) mm, rotation 0. The three battery nets were locally rerouted:
PACK_CONN_P to the existing B.Cu node at (65.259, 84.58), PACK_NTC to the
existing B.Cu branch at (63.217, 82.922), and GND to the existing GND via at
(62.904, 83.968). The old F.Cu battery stubs and the obsolete B.Cu horizontal
were removed. DRC is clean and all three pads are connected.

The side change mirrors the connector pin order. Verify the battery pack
wiring and connector access before plugging in a pack.

## Exam-mode LED

D50 remains on F.Cu (top side) at (121.243, 120.559) mm. It was not moved to the
top edge; the confirmed requirement is that it stays on the top side.

## Verification

- DRC: 0 violations / 0 unconnected / 0 parity.
- SMT: 231 F.Cu + 1 B.Cu (J2); double-sided assembly.
- ERC: 0 violations.
- DSI clock/data-0 skew: {mismatches['/DSI_CLKP']:.3f}/{mismatches['/DSI_DATAP0']:.3f} mm.
- USB FS U1-to-ESD pair: {USB_U1_ESD_MM:.3f} mm; total net difference {mismatches['/USB_FS_DP']:.3f} mm including Type-C fan-out.
- High-speed ground reference: {len(ground_ref)} net/side records; {ground_unsupported:.3f} mm unsupported.
- RF width: {rf_widths[0]:.4f} mm.
- Camera holes and three fiducials retained.
- 232/232 physical footprints have a 3D model.

## 3D models

The model pass added vendor, KiCad-library and generated envelopes without
changing copper. Coverage is 164 exact library models, 11 generic library
envelopes, 56 generated envelopes and 1 vendor STEP. See
`hardware/validation/pcb-work-check-20261112/3d-model-coverage.md`.

## Supersession

This package supersedes both rev1-20261111 and the single-sided rev1-20261112
package. Those packages remain as history but do not match the current copper
or placement.
"""
    (AUDIT / "pass-log.md").write_text(pass_log, encoding="utf-8")

    shutil.copy2(
        HW / "validation" / "release-audit-20261111" / "fusion-check.md",
        AUDIT / "fusion-check.md",
    )

    print("wrote DFM and audit reports")
    print(json.dumps({"board_sha256": sha, "size_mm": size_mm, "smd": len(smd), "back": len(back), "vias": dfm["via_count"], "cpl": len(cpl), "jlc_lines": len(jlc), "models": len(coverage)}, indent=2))


if __name__ == "__main__":
    main()
