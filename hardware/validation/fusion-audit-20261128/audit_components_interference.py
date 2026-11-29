"""Read-only component/timeline and interference audit for the active Fusion document."""
import json
import traceback
from collections import Counter, defaultdict
from pathlib import Path

import adsk.core
import adsk.fusion

OUT = Path(r"C:/Users/michael/Documents/GitHub/pop-calc/hardware/validation/fusion-audit-20261128")
OUT.mkdir(parents=True, exist_ok=True)


def safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def main():
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    report = {}

    # Unique component definitions and their child timelines.
    seen = {}
    for occ in root.allOccurrences:
        comp = occ.component
        if comp is None:
            continue
        token = safe(lambda: comp.entityToken, "") or safe(lambda: comp.name, "")
        if token in seen:
            seen[token]["occurrences"] += 1
            continue
        timeline = safe(lambda: comp.timeline)
        features = []
        if timeline is not None:
            for i in range(safe(lambda: timeline.count, 0)):
                item = timeline.item(i)
                entity = safe(lambda: item.entity)
                features.append({
                    "name": safe(lambda: item.name, ""),
                    "suppressed": safe(lambda: item.isSuppressed, False),
                    "health": safe(lambda: str(entity.healthState), "unknown") if entity else "unknown",
                    "message": safe(lambda: entity.errorOrWarningMessage, "") if entity else "",
                })
        seen[token] = {
            "name": safe(lambda: comp.name, ""),
            "token": token,
            "occurrences": 1,
            "bodies": safe(lambda: comp.bRepBodies.count, 0),
            "sketches": safe(lambda: comp.sketches.count, 0),
            "timeline_count": safe(lambda: timeline.count, 0) if timeline else 0,
            "timeline_issues": [f for f in features if f["health"] in ("Error", "Warning")],
            "timeline": features,
        }
    components = list(seen.values())
    name_counts = Counter(c["name"] for c in components)
    report["unique_components"] = len(components)
    report["duplicate_component_names"] = {
        name: count for name, count in name_counts.items() if count > 1
    }
    report["components_with_timeline_issues"] = [
        {"name": c["name"], "token": c["token"], "issues": c["timeline_issues"]}
        for c in components if c["timeline_issues"]
    ]
    report["components"] = sorted(components, key=lambda c: c["name"])

    # Key audit: every SW1..SW49 should have cap, retainer, stem and legend.
    top_keypad = next((o for o in root.occurrences if "Keypad" in o.component.name), None)
    key_rows = []
    if top_keypad is not None:
        for occ in top_keypad.childOccurrences:
            name = occ.component.name
            if name.startswith("SW") and " - " in name:
                ref = name.split(" - ", 1)[0]
                children = [c.component.name for c in occ.childOccurrences]
                key_rows.append({
                    "ref": ref,
                    "name": name,
                    "has_cap": any("Domed keycap" in x for x in children),
                    "has_retainer": any("TPU retainer" in x for x in children),
                    "has_stem": any("Actuator stem" in x for x in children),
                    "has_legend": any("Applied legend" in x for x in children),
                    "children": children,
                })
    report["keys"] = key_rows
    report["keys_missing_parts"] = [
        k for k in key_rows
        if not (k["has_cap"] and k["has_retainer"] and k["has_stem"] and k["has_legend"])
    ]
    report["key_count"] = len(key_rows)

    # Interference between selected top-level groups.
    groups = {o.component.name: o for o in root.occurrences}
    pairs = [
        ("07 Main PCB", "01 Enclosure"),
        ("07 Main PCB", "06 Battery bay"),
        ("07 Main PCB", "03 Focus LCD"),
        ("07 Main PCB", "05 Speaker"),
        ("03 Focus LCD", "01 Enclosure"),
        ("03 Focus LCD", "02 Keypad"),
        ("02 Keypad", "01 Enclosure"),
        ("04 Pop-up camera", "01 Enclosure"),
        ("04 Pop-up camera", "03 Focus LCD"),
        ("06 Battery bay", "01 Enclosure"),
        ("05 Speaker", "01 Enclosure"),
    ]
    results = []
    for a, b in pairs:
        occ_a = next((o for name, o in groups.items() if a in name), None)
        occ_b = next((o for name, o in groups.items() if b in name), None)
        if occ_a is None or occ_b is None:
            results.append({"a": a, "b": b, "error": "group not found"})
            continue
        try:
            coll = adsk.core.ObjectCollection.create()
            coll.add(occ_a)
            coll.add(occ_b)
            interference_input = design.createInterferenceInput(coll)
            interference_input.areCoincidentFacesIncluded = False
            found = design.analyzeInterference(interference_input)
            hits = []
            for i in range(found.count):
                hit = found.item(i)
                hits.append({
                    "one": safe(lambda: hit.entityOne.name, ""),
                    "two": safe(lambda: hit.entityTwo.name, ""),
                    "volume_mm3": safe(lambda: round(hit.volume * 1000.0, 4)),
                    "coincident": safe(lambda: hit.isCoincident, None),
                })
            hits.sort(key=lambda h: -(h["volume_mm3"] or 0))
            results.append({
                "a": a,
                "b": b,
                "count": len(hits),
                "total_volume_mm3": round(sum((h["volume_mm3"] or 0) for h in hits), 4),
                "largest": hits[:20],
            })
        except Exception as exc:
            results.append({"a": a, "b": b, "error": str(exc)})
    report["interference"] = results

    (OUT / "component-interference-audit.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )
    print(json.dumps({
        "unique_components": report["unique_components"],
        "duplicate_component_names": len(report["duplicate_component_names"]),
        "components_with_timeline_issues": len(report["components_with_timeline_issues"]),
        "keys": report["key_count"],
        "keys_missing_parts": len(report["keys_missing_parts"]),
        "interference": [
            {k: v for k, v in r.items() if k in ("a", "b", "count", "total_volume_mm3", "error")}
            for r in results
        ],
    }, indent=2))


def run(_context):
    try:
        main()
    except Exception:
        error = traceback.format_exc()
        (OUT / "component-interference-audit-error.txt").write_text(error, encoding="utf8")
        print(json.dumps({"success": False, "error": error[-4000:]}))
