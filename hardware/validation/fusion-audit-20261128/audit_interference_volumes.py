"""Read-only interference volumes for selected top-level groups."""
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


def main():
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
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
            hits = []
            for i in range(found.count):
                hit = found.item(i)
                body = safe(lambda: hit.interferenceBody)
                volume = safe(lambda: round(body.volume * 1000.0, 6), 0.0) if body else 0.0
                one = safe(lambda: hit.entityOne.name, "")
                two = safe(lambda: hit.entityTwo.name, "")
                one_comp = safe(lambda: hit.entityOne.parentComponent.name, "")
                two_comp = safe(lambda: hit.entityTwo.parentComponent.name, "")
                if one_comp == "":
                    one_comp = safe(lambda: hit.entityOne.component.name, "")
                if two_comp == "":
                    two_comp = safe(lambda: hit.entityTwo.component.name, "")
                hits.append({
                    "one": one,
                    "one_component": one_comp,
                    "two": two,
                    "two_component": two_comp,
                    "volume_mm3": volume,
                    "has_body": body is not None,
                })
            hits.sort(key=lambda h: -(h.get("volume_mm3") or 0))
            results.append({
                "a": a,
                "b": b,
                "count": len(hits),
                "total_volume_mm3": round(sum((h.get("volume_mm3") or 0) for h in hits), 6),
                "largest": hits[:20],
            })
        except Exception as exc:
            results.append({"a": a, "b": b, "error": str(exc)})
    (OUT / "interference-volumes.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print(json.dumps([
        {k: v for k, v in r.items() if k in ("a", "b", "count", "total_volume_mm3", "error")}
        for r in results
    ], indent=2))


def run(_context):
    try:
        main()
    except Exception:
        error = traceback.format_exc()
        (OUT / "interference-volumes-error.txt").write_text(error, encoding="utf8")
        print(json.dumps({"success": False, "error": error[-4000:]}))
