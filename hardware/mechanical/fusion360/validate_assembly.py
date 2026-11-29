"""Measure cross-subassembly clearance and wake button protrusion in the active V7 assembly."""

from collections import defaultdict
import json
from pathlib import Path

import adsk.core
import adsk.fusion


GROUPS = {
    "case": "01 Enclosure and service hardware",
    "keys": "02 Keypad - 49 keys",
    "screen": "03 Focus LCD and display interconnect",
    "camera": "04 Pop-up camera - retracted",
    "speaker": "05 Speaker and seal",
    "battery": "06 Battery bay - fit reference",
    "pcb": "07 Main PCB - thin top-bar release",
}
INTERFACES = (
    ("pcb", "case"), ("pcb", "battery"), ("pcb", "screen"), ("pcb", "speaker"),
    ("screen", "case"), ("screen", "keys"), ("keys", "case"),
    ("camera", "case"), ("camera", "screen"), ("battery", "case"),
    ("speaker", "case"),
)


def owner(body, names, component_groups):
    context = body.assemblyContext
    if context:
        occurrence = context.fullPathName.split("+", 1)[0]
        if occurrence in names:
            return names[occurrence]
    candidates = component_groups[body.parentComponent.name]
    return next(iter(candidates)) if len(candidates) == 1 else None


def interference(design, occurrences, names, component_groups, a, b):
    selection = adsk.core.ObjectCollection.create()
    selection.add(occurrences[a])
    selection.add(occurrences[b])
    request = design.createInterferenceInput(selection)
    request.areCoincidentFacesIncluded = False
    hits = design.analyzeInterference(request)
    matching = []
    internal = 0
    for hit in hits:
        first = adsk.fusion.BRepBody.cast(hit.entityOne)
        second = adsk.fusion.BRepBody.cast(hit.entityTwo)
        if first is None or second is None:
            raise ValueError(f"Unidentified interference on {a} against {b}")
        first_group = owner(first, names, component_groups)
        second_group = owner(second, names, component_groups)
        if first_group not in (a, b) or second_group not in (a, b):
            raise ValueError(
                f"Ambiguous interference on {a} against {b} involving "
                f"{first.parentComponent.name} and {second.parentComponent.name}"
            )
        if first_group == second_group:
            internal += 1
            continue
        overlap = hit.interferenceBody
        if overlap is None:
            raise ValueError(f"Interference volume unavailable on {a} against {b}")
        matching.append({
            "components": [first.parentComponent.name, second.parentComponent.name],
            "volume_mm3": round(overlap.volume * 1000, 6),
        })
    return {
        "interface": [a, b],
        "within_group_hits": internal,
        "cross_group_hits": matching,
        "volume_mm3": round(sum(hit["volume_mm3"] for hit in matching), 6),
    }


def audit(design, cloud_name):
    root = design.rootComponent
    top = {o.component.name: o for o in root.occurrences}
    occurrences = {label: top[name] for label, name in GROUPS.items()}
    names = {o.name: label for label, o in occurrences.items()}
    component_groups = defaultdict(set)
    for label, occurrence in occurrences.items():
        component_groups[occurrence.component.name].add(label)
        for child in occurrence.component.allOccurrences:
            component_groups[child.component.name].add(label)
    parts = {o.component.name: o for o in occurrences["case"].component.allOccurrences}
    sleeve = parts["V7 wraparound sleeve"].bRepBodies.item(0)
    wake = parts["Parametric pill wake button"].bRepBodies.item(0)
    protrusion = (wake.boundingBox.maxPoint.x - sleeve.boundingBox.maxPoint.x) * 10
    if abs(protrusion - 1.18) > 0.01:
        raise ValueError(f"Wake button protrusion is {protrusion:.3f} mm")
    return {
        "fusion_document": cloud_name,
        "user_parameters": design.userParameters.count,
        "wake_button_protrusion_mm": round(protrusion, 3),
        "interfaces": [
            interference(design, occurrences, names, component_groups, a, b)
            for a, b in INTERFACES
        ],
        "physical_tests_run": False,
    }


def run(_context):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        raise ValueError("Open the complete V7 Fusion design")
    results = audit(design, app.activeDocument.name)
    output = Path(__file__).with_name("assembly-clearance.json")
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(output)
