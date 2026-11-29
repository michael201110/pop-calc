"""Read-only audit of the active Fusion document.

Run through hardware/tools/run_fusion_script.py --read-only.
Writes a JSON report next to this script and prints a compact summary.
"""
import json
import math
import traceback
from pathlib import Path

import adsk.core
import adsk.fusion

OUT = Path(r"C:/Users/michael/Documents/GitHub/pop-calc/hardware/validation/fusion-audit-20261128")
OUT.mkdir(parents=True, exist_ok=True)


def mm(value):
    return round(value * 10.0, 4)


def safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def point_mm(p):
    return [mm(p.x), mm(p.y), mm(p.z)]


def body_bbox_world(body, occurrence):
    bb = body.boundingBox
    if bb is None:
        return None
    corners = []
    for x in (bb.minPoint.x, bb.maxPoint.x):
        for y in (bb.minPoint.y, bb.maxPoint.y):
            for z in (bb.minPoint.z, bb.maxPoint.z):
                p = adsk.core.Point3D.create(x, y, z)
                if occurrence is not None:
                    p.transformBy(occurrence.transform2)
                corners.append(p)
    return [
        round(min(p.x for p in corners) * 10.0, 4),
        round(min(p.y for p in corners) * 10.0, 4),
        round(min(p.z for p in corners) * 10.0, 4),
        round(max(p.x for p in corners) * 10.0, 4),
        round(max(p.y for p in corners) * 10.0, 4),
        round(max(p.z for p in corners) * 10.0, 4),
    ]


def collect_parameters(design):
    rows = []
    for p in design.allParameters:
        rows.append({
            "name": safe(lambda: p.name, ""),
            "expression": safe(lambda: p.expression, ""),
            "value_internal": safe(lambda: round(p.value, 8)),
            "unit": safe(lambda: p.unit, ""),
            "is_user": safe(lambda: p.isUserParameter, False),
            "comment": safe(lambda: p.comment, ""),
        })
    return rows


def collect_timeline(design):
    rows = []
    timeline = design.timeline
    for i in range(timeline.count):
        item = timeline.item(i)
        entity = safe(lambda: item.entity)
        row = {
            "index": i,
            "name": safe(lambda: item.name, ""),
            "suppressed": safe(lambda: item.isSuppressed, False),
            "position": safe(lambda: item.position, -1),
        }
        if entity is not None:
            row["health"] = safe(lambda: str(entity.healthState), "unknown")
            row["message"] = safe(lambda: entity.errorOrWarningMessage, "")
            row["type"] = safe(lambda: type(entity).__name__, "")
        rows.append(row)
    return rows


def main():
    app = adsk.core.Application.get()
    doc = app.activeDocument
    if doc is None:
        raise RuntimeError("No active Fusion document")
    design = adsk.fusion.Design.cast(app.activeProduct)
    report = {
        "fusion_version": safe(lambda: app.version, ""),
        "document": {
            "name": safe(lambda: doc.name, ""),
            "data_file_name": safe(lambda: doc.dataFile.name, ""),
            "data_file_id": safe(lambda: doc.dataFile.id, ""),
            "version": safe(lambda: doc.dataFile.versionNumber, -1),
            "is_modified": safe(lambda: doc.isModified, None),
            "is_saved": safe(lambda: doc.isSaved, None),
            "is_read_only": safe(lambda: doc.isReadOnly, None),
            "document_type": safe(lambda: str(doc.documentType), ""),
        },
        "product_type": safe(lambda: str(app.activeProduct.productType), ""),
        "design_type": safe(lambda: str(design.designType), ""),
        "units": safe(lambda: design.unitsManager.defaultLengthUnits, ""),
    }
    if design is None:
        report["error"] = "Active product is not a Fusion design"
        (OUT / "open-design-audit.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        print(json.dumps(report))
        return

    root = design.rootComponent
    report["root_component"] = {
        "name": safe(lambda: root.name, ""),
        "bodies": safe(lambda: root.bRepBodies.count, 0),
        "sketches": safe(lambda: root.sketches.count, 0),
        "occurrences": safe(lambda: root.occurrences.count, 0),
        "all_occurrences": safe(lambda: root.allOccurrences.count, 0),
        "is_visible": safe(lambda: root.isVisible, None),
    }
    report["timeline_count"] = safe(lambda: design.timeline.count, 0)
    report["timeline_marker"] = safe(lambda: design.timeline.markerPosition, -1)
    report["parameters"] = collect_parameters(design)
    report["timeline"] = collect_timeline(design)

    occurrences = []
    all_bodies = []
    component_names = {}
    for occ in root.allOccurrences:
        comp = occ.component
        if comp is None:
            continue
        body_rows = []
        for body in comp.bRepBodies:
            bb = body_bbox_world(body, occ)
            row = {
                "name": safe(lambda: body.name, ""),
                "is_solid": safe(lambda: body.isSolid, None),
                "is_visible": safe(lambda: body.isVisible, None),
                "volume_mm3": safe(lambda: round(body.volume * 1000.0, 4)),
                "area_mm2": safe(lambda: round(body.area * 100.0, 4)),
                "material": safe(lambda: body.material.name, ""),
                "appearance": safe(lambda: body.appearance.name, ""),
                "bbox_mm": bb,
            }
            body_rows.append(row)
            all_bodies.append(row)
        row = {
            "name": safe(lambda: comp.name, ""),
            "path": safe(lambda: occ.fullPathName, ""),
            "is_visible": safe(lambda: occ.isVisible, None),
            "is_referenced": safe(lambda: occ.isReferencedComponent, None),
            "bodies": body_rows,
            "occurrences": safe(lambda: comp.occurrences.count, 0),
            "sketches": safe(lambda: comp.sketches.count, 0),
        }
        occurrences.append(row)
        component_names[row["name"]] = component_names.get(row["name"], 0) + 1

    report["occurrence_count"] = len(occurrences)
    report["body_count"] = len(all_bodies)
    report["occurrences"] = occurrences
    report["component_name_counts"] = component_names

    # Root-level bodies (parts modeled directly in the root component).
    root_bodies = []
    for body in root.bRepBodies:
        bb = body_bbox_world(body, None)
        row = {
            "name": safe(lambda: body.name, ""),
            "is_solid": safe(lambda: body.isSolid, None),
            "is_visible": safe(lambda: body.isVisible, None),
            "volume_mm3": safe(lambda: round(body.volume * 1000.0, 4)),
            "area_mm2": safe(lambda: round(body.area * 100.0, 4)),
            "material": safe(lambda: body.material.name, ""),
            "appearance": safe(lambda: body.appearance.name, ""),
            "bbox_mm": bb,
        }
        root_bodies.append(row)
        all_bodies.append(row)
    report["root_bodies"] = root_bodies

    # Sketches, constraints and profiles.
    sketches = []
    under_constrained = []
    for occ in root.allOccurrences:
        comp = occ.component
        if comp is None:
            continue
        for sk in comp.sketches:
            row = {
                "component": safe(lambda: comp.name, ""),
                "name": safe(lambda: sk.name, ""),
                "is_fully_constrained": safe(lambda: sk.isFullyConstrained, None),
                "is_visible": safe(lambda: sk.isVisible, None),
                "profiles": safe(lambda: sk.profiles.count, 0),
                "curves": safe(lambda: sk.sketchCurves.count, 0),
            }
            sketches.append(row)
            if row["is_fully_constrained"] is False:
                under_constrained.append(row)
    for sk in root.sketches:
        row = {
            "component": safe(lambda: root.name, ""),
            "name": safe(lambda: sk.name, ""),
            "is_fully_constrained": safe(lambda: sk.isFullyConstrained, None),
            "is_visible": safe(lambda: sk.isVisible, None),
            "profiles": safe(lambda: sk.profiles.count, 0),
            "curves": safe(lambda: sk.sketchCurves.count, 0),
        }
        sketches.append(row)
        if row["is_fully_constrained"] is False:
            under_constrained.append(row)
    report["sketch_count"] = len(sketches)
    report["under_constrained_sketches"] = under_constrained
    report["sketches"] = sketches

    # Overall bounds from all body boxes.
    boxes = [b["bbox_mm"] for b in all_bodies if b.get("bbox_mm")]
    if boxes:
        report["bounds_mm"] = {
            "min": [min(b[0] for b in boxes), min(b[1] for b in boxes), min(b[2] for b in boxes)],
            "max": [max(b[3] for b in boxes), max(b[4] for b in boxes), max(b[5] for b in boxes)],
        }
        report["bounds_mm"]["size"] = [
            round(report["bounds_mm"]["max"][i] - report["bounds_mm"]["min"][i], 4) for i in range(3)
        ]

    # Health flags.
    errors = [t for t in report["timeline"] if t.get("health") in ("Error", "Warning")]
    report["timeline_health_issues"] = errors
    report["bodies_without_material"] = [b["name"] for b in all_bodies if not b.get("material")]
    report["non_solid_bodies"] = [b["name"] for b in all_bodies if b.get("is_solid") is False]
    report["zero_volume_bodies"] = [b["name"] for b in all_bodies if b.get("volume_mm3") == 0]
    report["negative_parameters"] = [
        p for p in report["parameters"]
        if isinstance(p.get("value_internal"), (int, float)) and p["value_internal"] < 0
    ]

    # Component visibility summary.
    hidden = [o["path"] for o in occurrences if o.get("is_visible") is False]
    report["hidden_occurrences"] = hidden

    (OUT / "open-design-audit.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    summary = {
        "document": report["document"]["name"],
        "saved": report["document"]["is_saved"],
        "modified": report["document"]["is_modified"],
        "units": report["units"],
        "timeline": report["timeline_count"],
        "parameters": len(report["parameters"]),
        "occurrences": report["occurrence_count"],
        "bodies": report["body_count"],
        "sketches": report["sketch_count"],
        "under_constrained_sketches": len(under_constrained),
        "timeline_health_issues": len(errors),
        "hidden_occurrences": len(hidden),
        "bounds_mm": report.get("bounds_mm"),
    }
    print(json.dumps(summary, indent=2))


def run(_context):
    try:
        main()
    except Exception:
        error = traceback.format_exc()
        (OUT / "open-design-audit-error.txt").write_text(error, encoding="utf8")
        print(json.dumps({"success": False, "error": error[-4000:]}))
