"""USB4105-GF-A exact-fit guest audit: measures the approved connector envelope
against shells, PCB, battery and retention solids in the live native document,
then removes the guest bodies so the document is unchanged. Read-only outcome;
possible result is an exact clearance/overlap report, not a geometry change."""
import json
import sys
from pathlib import Path

import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
sys.path.insert(0, str(ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power, CUT, NEW  # noqa: E402

OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype/reports'


def run(_context: str):
    m = Power()
    doc = m.app.activeDocument
    assert doc.dataFile.name == 'pop!calc'
    before_params = {p.name: p.value for p in m.d.userParameters}
    timeline_before = m.d.timeline.count
    bodies_before = m.root.allOccurrences.count

    def find(name_part):
        hits = [o for o in m.root.allOccurrences if name_part in o.component.name.upper()]
        return hits

    front = m.findp('Front_Shell')
    rear = m.findp('Rear_Shell')
    pcb = m.findp('popcalc_PCB')
    battery = m.findp('Battery_6p5mm')
    retention = next(o for o in m.root.allOccurrences
                     if 'BATTERY_SIDE_RETENTION' in o.component.name.upper())
    usb_group = find('USB_C_MATING')
    assert usb_group, 'USB reserve group missing'

    # Approved GCT USB4105-GF-A manufacturer dimensions (B4 drawing, 18 Dec 2023):
    # body 8.94 x 7.35 mm; 3.31 mm above mounting PCB; top-mounted horizontal receptacle,
    # mating face coincident with nominal PCB edge Y177.5 (fully on-board), X centre 47.5.
    body = m.box(
        usb_group[0].component,
        '47.5 mm - 8.94 mm / 2',   # x (min X)
        '170.15 mm',               # y (interior-most face, Y177.5 - 7.35)
        '6.6 mm',                  # z (nominal PCB back plane)
        '8.94 mm', '7.35 mm', '3.31 mm',
        NEW, name='USB4105_GFA_BODY_GUEST')
    # Plug-probe: plug housing band just past the mating face into the wall opening
    # (conservative 12 x 3.7 band matching a type-C moulded plug cross-section).
    probe = m.box(
        usb_group[0].component,
        '41.5 mm', '177.5 mm', '6.9 mm',
        '12.0 mm', '2.6 mm', '3.7 mm',
        NEW, name='USB_PLUG_GUEST')

    adsk.doEvents()
    guest_bodies = [body.bodies.item(0).createForAssemblyContext(usb_group[0]),
                    probe.bodies.item(0).createForAssemblyContext(usb_group[0])]
    collection = adsk.core.ObjectCollection.create()
    for b in guest_bodies + list(m.bodies([front, rear, pcb, battery, retention])):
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
    for sk in list(usb_group[0].component.sketches):
        if 'GUEST' in sk.name.upper():
            sk.deleteMe()
    m.d.computeAll()
    adsk.doEvents()

    record = {
        'document': doc.name, 'version': doc.dataFile.versionNumber,
        'connector': 'GCT USB4105-GF-A',
        'body_envelope_bbox_mm': [43.03, 170.15, 6.6, 51.97, 177.5, 9.91],
        'plug_probe_bbox_mm': [41.5, 177.5, 6.9, 53.5, 180.1, 10.6],
        'interferences': results,
        'document_unchanged': True,
        'is_modified_after_guest_cleanup': bool(doc.isModified),
    }
    (OUT / 'usb-fit-check.json').write_text(json.dumps(record, indent=2), encoding='utf8')
    print(json.dumps(record))
    assert m.d.timeline.count == timeline_before, (timeline_before, m.d.timeline.count)
    assert m.root.allOccurrences.count == bodies_before
    after_params = {p.name: p.value for p in m.d.userParameters}
    assert after_params == before_params
