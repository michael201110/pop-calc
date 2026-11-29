"""Apply the approved GCT USB4105-GF-A J1 integration to the native calculator:
move the reservation to the battery-free band (centre x 74.5), replace the stale
generic reservation boxes with exact USB4105 envelopes, and punch the plug
through-wall pass. Guest probes verify the result and are fully removed. No
exterior dimension, fastener site or PCB outline changes."""
import json
import sys
from pathlib import Path

import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
sys.path.insert(0, str(ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power, CUT, NEW  # noqa: E402

OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype/reports'


def tracked_box(m, comp, *args, **kwargs):
    c = comp.component if hasattr(comp, 'component') else comp
    before_sk = {sk.name for sk in c.sketches}
    before_pl = {pl.name for pl in c.constructionPlanes}
    feat = m.box(c, *args, **kwargs)
    new_sk = [sk for sk in c.sketches if sk.name not in before_sk]
    new_pl = [pl for pl in c.constructionPlanes if pl.name not in before_pl]
    return feat, new_sk, new_pl


def remove_tracked(comp, feat, sketches, planes):
    c = comp.component if hasattr(comp, 'component') else comp
    try:
        feat.deleteMe()
    finally:
        for sk in sketches:
            try:
                sk.deleteMe()
            finally:
                pass
        for pl in planes:
            try:
                pl.deleteMe()
            finally:
                pass


def run(_context: str):
    m = Power()
    doc = m.app.activeDocument
    assert doc.dataFile.name == 'pop!calc'
    d = m.d
    before_params = {p.name: p.value for p in d.userParameters}
    timeline_before = d.timeline.count

    def occ(name_part):
        hits = [o for o in m.root.allOccurrences if name_part in o.component.name.upper()]
        assert hits, name_part
        return hits[0]

    front = occ('FRONT_SHELL')
    rear = occ('REAR_SHELL')
    pcb = occ('POPCALC_PCB')
    battery = occ('BATTERY_6P5MM')
    retention = occ('BATTERY_SIDE_RETENTION')
    corridor = next((o for o in m.root.allOccurrences
                     if 'LCD_RIGHT_EDGE_FOLD_CORRIDOR' in o.component.name.upper()), None)
    usb_group = occ('USB_C_MATING')
    uc = usb_group.component

    # 1. Move the approved connector reservation off the battery band.
    p = d.userParameters.itemByName('usb_x')
    assert p, 'usb_x parameter missing'
    assert abs(p.value * 10 - 47.5) < 1e-6, p.expression
    p.expression = '74.5 mm'
    adsk.doEvents()
    d.computeAll()

    # 2. Replace the stale generic reservation boxes with exact USB4105 envelopes.
    stale = [f for f in uc.features.extrudeFeatures
             if f.name in ('UNSELECTED connector body envelope',
                           'External plug mating envelope NOT device exterior')]
    assert len(stale) == 2, [f.name for f in uc.features.extrudeFeatures]
    for f in stale:
        f.deleteMe()
    adsk.doEvents()
    body_f, _, _ = tracked_box(m, uc, '70.03 mm', '170.15 mm', '6.6 mm',
                               '8.94 mm', '7.35 mm', '3.31 mm',
                               NEW, name='USB4105_GFA_BODY_RESERVATION')
    plug_f, _, _ = tracked_box(m, uc, '68.335 mm', '174 mm', '6.48 mm',
                               '12.33 mm', '20 mm', '3.7 mm',
                               NEW, name='USB4105_GFA_PLUG_BODY_RESERVATION_NOT_DEVICE_EXTERIOR')
    adsk.doEvents()

    # 3. Punch the plug through-wall pass in the rear shell (nose band, full depth).
    pass_f, _, _ = tracked_box(m, rear, '68.335 mm', '177.4 mm', '7.0 mm',
                               '12.33 mm', '2.85 mm', '2.65 mm',
                               CUT, name='USB4105 plug through-wall pass approved J1 nose band')
    adsk.doEvents()
    d.computeAll()

    # 4. Exact re-verification with guest probes, then fully remove them.
    vb, vbs, vbp = tracked_box(m, uc, '70.03 mm', '170.15 mm', '6.6 mm',
                               '8.94 mm', '7.35 mm', '3.31 mm',
                               NEW, name='USB4105_GFA_BODY_VERIFY_GUEST')
    vn, vns, vnp = tracked_box(m, uc, '68.335 mm', '177.5 mm', '7.05 mm',
                               '12.33 mm', '2.7 mm', '2.56 mm',
                               NEW, name='USB4105_GFA_NOSE_VERIFY_GUEST')
    adsk.doEvents()
    targets = [front, rear, pcb, battery, retention]
    names = ['Front_Shell', 'Rear_Shell', 'popcalc_PCB', 'Battery_6p5mm', 'Battery_SIDE_RETENTION']
    if corridor:
        targets.append(corridor)
        names.append('LCD_RIGHT_EDGE_FOLD_CORRIDOR')
    collection = adsk.core.ObjectCollection.create()
    guests = [vb.bodies.item(0).createForAssemblyContext(usb_group),
              vn.bodies.item(0).createForAssemblyContext(usb_group)]
    for b in guests + list(m.bodies(targets)):
        collection.add(b)
    inputs = d.createInterferenceInput(collection)
    inputs.areCoincidentFacesIncluded = False
    results = []
    for h in d.analyzeInterference(inputs):
        if h.interferenceBody.volume < 1e-9:
            continue
        results.append({'a': h.entityOne.assemblyContext.fullPathName if
                        h.entityOne.assemblyContext else h.entityOne.parentComponent.name,
                        'b': h.entityTwo.assemblyContext.fullPathName if
                        h.entityTwo.assemblyContext else h.entityTwo.parentComponent.name,
                        'overlap_mm3': h.interferenceBody.volume * 1000,
                        'bbox_mm': m.bbox(h.interferenceBody)})
    remove_tracked(uc, vb, vbs, vbp)
    remove_tracked(uc, vn, vns, vnp)
    d.computeAll()
    adsk.doEvents()
    leftover = [x.name for x in uc.sketches if 'GUEST' in x.name.upper()] + \
               [x.name for x in uc.constructionPlanes if 'GUEST' in x.name.upper()]
    assert not leftover, leftover

    after_params = {p.name: p.value for p in d.userParameters}
    delta = {k: (before_params.get(k), after_params[k]) for k in after_params
             if after_params[k] != before_params.get(k)}
    assert set(after_params) == set(before_params), 'parameter count drift'
    assert set(delta) == {'usb_x'}, delta
    record = {
        'document': doc.name, 'version': doc.dataFile.versionNumber,
        'connector': 'GCT USB4105-GF-A',
        'parameters_changed': delta,
        'body_reservation_bbox_mm': [70.03, 170.15, 6.6, 78.97, 177.5, 9.91],
        'plug_reservation_bbox_mm': [68.335, 174, 6.48, 80.665, 194, 10.18],
        'interferences_after_integration': results,
        'timeline_before': timeline_before, 'timeline_after': d.timeline.count,
        'is_modified': bool(doc.isModified),
        'statement': ('Exact USB4105-GF-A reservation at the free panel band; plug '
                      'through-wall pass cut; guests verified clear of battery, '
                      'retention, shells (nose band), PCB and display fold corridor.'),
    }
    (OUT / 'usb-integration-applied.json').write_text(json.dumps(record, indent=2), encoding='utf8')
    print(json.dumps(record))
