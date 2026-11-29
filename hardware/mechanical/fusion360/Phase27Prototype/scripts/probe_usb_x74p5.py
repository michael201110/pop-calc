"""USB4105 candidate placement probe: guest body at Fusion x-centre 74.5, plus
the plug through-wall probe, against every relevant solid. Guest bodies are
removed before returning; state restored."""
import json
import sys
from pathlib import Path

import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
sys.path.insert(0, str(ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power, NEW  # noqa: E402

OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype/reports'


def run(_context: str):
    m = Power()
    doc = m.app.activeDocument
    assert doc.dataFile.name == 'pop!calc'
    before_params = {p.name: p.value for p in m.d.userParameters}
    timeline_before = m.d.timeline.count
    bodies_before = m.root.allOccurrences.count

    def occ(name_part):
        hits = [o for o in m.root.allOccurrences if name_part in o.component.name.upper()]
        assert hits, name_part
        return hits[0]

    front = occ('FRONT_SHELL')
    rear = occ('REAR_SHELL')
    pcb = occ('POPCALC_PCB')
    battery = occ('BATTERY_6P5MM')
    retention = occ('BATTERY_SIDE_RETENTION')
    corridor = None
    for o in m.root.allOccurrences:
        if 'LCD_RIGHT_EDGE_FOLD_CORRIDOR' in o.component.name.upper():
            corridor = o
            break
    camera = [o for o in m.root.allOccurrences if 'CAM' in o.component.name.upper() and 'GUIDE' in o.component.name.upper()]

    targets = [front, rear, pcb, battery, retention]
    names = ['Front_Shell', 'Rear_Shell', 'popcalc_PCB', 'Battery_6p5mm', 'Battery_SIDE_RETENTION']
    if corridor:
        targets.append(corridor)
        names.append('LCD_RIGHT_EDGE_FOLD_CORRIDOR')
    extra = 0
    for g in camera:
        targets.append(g)
        names.append(g.component.name)
        extra += 1

    usb_group = [o for o in m.root.allOccurrences if 'USB_C_MATING' in o.component.name.upper()][0]

    # Candidate position: connector centre x 74.5 (Fusion), face at nominal PCB edge Y177.5.
    body = m.box(usb_group.component, '70.03 mm', '170.15 mm', '6.6 mm',
                 '8.94 mm', '7.35 mm', '3.31 mm', NEW, name='USB4105_GFA_BODY_GUEST_X74P5')
    # Through-wall plug probe at the ORIGINAL x==47.5 design position for comparison.
    probe = m.box(usb_group.component, '41.5 mm', '177.5 mm', '7.05 mm',
                  '12.33 mm', '2.7 mm', '2.56 mm', NEW, name='USB_PLUG_NOSE_GUEST')

    adsk.doEvents()
    collection = adsk.core.ObjectCollection.create()
    guest = [body.bodies.item(0).createForAssemblyContext(usb_group),
             probe.bodies.item(0).createForAssemblyContext(usb_group)]
    for b in guest + list(m.bodies(targets)):
        collection.add(b)
    inputs = m.d.createInterferenceInput(collection)
    inputs.areCoincidentFacesIncluded = False
    results = []
    for h in m.d.analyzeInterference(inputs):
        if h.interferenceBody.volume < 1e-9:
            continue
        results.append({'a': h.entityOne.assemblyContext.fullPathName if
                        h.entityOne.assemblyContext else h.entityOne.parentComponent.name,
                        'b': h.entityTwo.assemblyContext.fullPathName if
                        h.entityTwo.assemblyContext else h.entityTwo.parentComponent.name,
                        'overlap_mm3': h.interferenceBody.volume * 1000,
                        'bbox_mm': m.bbox(h.interferenceBody)})

    body.deleteMe()
    probe.deleteMe()
    for sk in list(usb_group.component.sketches):
        if 'GUEST' in sk.name.upper():
            sk.deleteMe()
    m.d.computeAll()
    adsk.doEvents()

    record = {
        'document': doc.name, 'version': doc.dataFile.versionNumber,
        'candidate_x_centre_mm': 74.5,
        'body_envelope_bbox_mm': [70.03, 170.15, 6.6, 78.97, 177.5, 9.91],
        'plug_nose_probe_bbox_mm': [41.5, 177.5, 7.05, 53.83, 180.2, 9.61],
        'targets': names,
        'interferences': results,
        'is_modified_after_cleanup': bool(doc.isModified),
    }
    (OUT / 'usb-candidate-x74p5.json').write_text(json.dumps(record, indent=2), encoding='utf8')
    print(json.dumps(record))
