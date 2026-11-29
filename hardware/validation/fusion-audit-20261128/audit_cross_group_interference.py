"""Read-only cross-group interference audit, excluding intra-group model overlaps."""
import json
import traceback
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


def collect_bodies(occ, top_name, body_map):
    for body in safe(lambda: occ.bRepBodies, []) or []:
        token = safe(lambda: body.entityToken, "")
        if token:
            body_map[token] = {"top": top_name, "path": safe(lambda: occ.fullPathName, "")}
    for child in safe(lambda: occ.childOccurrences, []) or []:
        collect_bodies(child, top_name, body_map)


def main():
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    body_map = {}
    tops = {}
    for occ in root.occurrences:
        name = occ.component.name
        tops[name] = occ
        collect_bodies(occ, name, body_map)

    groups = [
        "07 Main PCB - thin top-bar release",
        "01 Enclosure and service hardware",
        "06 Battery bay - fit reference",
        "03 Focus LCD and display interconnect",
        "02 Keypad - 49 keys",
        "04 Pop-up camera - retracted",
        "05 Speaker and seal",
    ]
    pairs = [
        (groups[0], groups[1]),
        (groups[0], groups[2]),
        (groups[0], groups[3]),
        (groups[0], groups[6]),
        (groups[3], groups[1]),
        (groups[3], groups[4]),
        (groups[4], groups[1]),
        (groups[5], groups[1]),
        (groups[5], groups[3]),
        (groups[2], groups[1]),
        (groups[6], groups[1]),
    ]
    results = []
    for a, b in pairs:
        occ_a, occ_b = tops.get(a), tops.get(b)
        if not occ_a or not occ_b:
            results.append({"a": a, "b": b, "error": "group not found"})
            continue
        try:
            coll = adsk.core.ObjectCollection.create()
            coll.add(occ_a)
            coll.add(occ_b)
            ii = design.createInterferenceInput(coll)
            ii.areCoincidentFacesIncluded = False
            found = design.analyzeInterference(ii)
            cross = []
            intra = 0
            for i in range(found.count):
                hit = found.item(i)
                one = safe(lambda: hit.entityOne)
                two = safe(lambda: hit.entityTwo)
                if not one or not two:
                    continue
                t1 = body_map.get(safe(lambda: one.entityToken, ""), {}).get("top")
                t2 = body_map.get(safe(lambda: two.entityToken, ""), {}).get("top")
                if t1 is None or t2 is None:
                    p1 = safe(lambda: one.assemblyContext.fullPathName, "")
                    p2 = safe(lambda: two.assemblyContext.fullPathName, "")
                    t1 = next((name for name in tops if p1.startswith(name)), p1)
                    t2 = next((name for name in tops if p2.startswith(name)), p2)
                if t1 == t2:
                    intra += 1
                    continue
                body = safe(lambda: hit.interferenceBody)
                volume = safe(lambda: round(body.volume * 1000.0, 6), 0.0) if body else 0.0
                cross.append({
                    "a_top": t1,
                    "b_top": t2,
                    "a_component": safe(lambda: one.parentComponent.name, ""),
                    "b_component": safe(lambda: two.parentComponent.name, ""),
                    "a_body": safe(lambda: one.name, ""),
                    "b_body": safe(lambda: two.name, ""),
                    "volume_mm3": volume,
                    "a_context": safe(lambda: one.assemblyContext.fullPathName, ""),
                    "b_context": safe(lambda: two.assemblyContext.fullPathName, ""),
                })
            cross.sort(key=lambda h: -(h.get("volume_mm3") or 0))
            results.append({
                "a": a,
                "b": b,
                "cross_group_count": len(cross),
                "cross_group_volume_mm3": round(sum(h["volume_mm3"] for h in cross), 6),
                "intra_group_results_ignored": intra,
                "largest": cross[:25],
            })
        except Exception as exc:
            results.append({"a": a, "b": b, "error": str(exc)})
    (OUT / "cross-group-interference.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print(json.dumps([
        {k: v for k, v in r.items() if k in ("a", "b", "cross_group_count", "cross_group_volume_mm3", "intra_group_results_ignored", "error")}
        for r in results
    ], indent=2))


def run(_context):
    try:
        main()
    except Exception:
        error = traceback.format_exc()
        (OUT / "cross-group-interference-error.txt").write_text(error, encoding="utf8")
        print(json.dumps({"success": False, "error": error[-4000:]}))
