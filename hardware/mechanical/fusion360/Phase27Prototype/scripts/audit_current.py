"""Read the current saved Fusion geometry, including every key/hole/guide centre."""
import sys
import json
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
sys.path.insert(0, str(ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power
OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype'


def run(_context: str):
    m = Power()
    doc = m.app.activeDocument
    assert doc.dataFile.name == 'pop!calc' and not doc.isModified
    assert not m.errors(), m.errors()
    keys = []
    for o in m.root.allOccurrences:
        at = (o.nativeObject or o).attributes.itemByName('Phase25', 'key_reference')
        if at:
            bb = m.bbox(o)
            keys.append({'switch': at.value, 'path': o.fullPathName, 'bbox_mm': bb,
                         'x_mm': (bb[0] + bb[3]) / 2, 'y_mm': (bb[1] + bb[4]) / 2})
    front = m.findp('Front_Shell')
    holes = next(s for s in front.component.sketches if s.name == '49 circular openings USER UPDATED VERTICAL SPACING')
    hole_centres = []
    for ci in holes.sketchCurves.sketchCircles:
        p = holes.sketchToModelSpace(ci.centerSketchPoint.geometry)
        p.transformBy(front.transform2)
        hole_centres.append({'x_mm': p.x * 10, 'y_mm': p.y * 10, 'diameter_mm': ci.radius * 20})
    guide = m.findp('P26_KEYED_GUIDE')
    sk = next(s for s in guide.component.sketches if s.name.startswith('49 constrained keyed stem bores'))
    lines = sk.sketchCurves.sketchLines
    assert lines.count == 196
    guide_centres = []
    for i in range(0, 196, 4):
        pts = [sk.sketchToModelSpace(lines.item(j).startSketchPoint.geometry) for j in range(i, i + 4)]
        for p in pts:
            p.transformBy(guide.transform2)
        xx, yy = [p.x * 10 for p in pts], [p.y * 10 for p in pts]
        guide_centres.append({'x_mm': (min(xx) + max(xx)) / 2, 'y_mm': (min(yy) + max(yy)) / 2,
                              'width_mm': max(xx) - min(xx), 'height_mm': max(yy) - min(yy)})
    assert len(keys) == len(hole_centres) == len(guide_centres) == 49
    for key in keys:
        for source in [hole_centres, guide_centres]:
            hits = [p for p in source if abs(p['x_mm'] - key['x_mm']) < .001 and abs(p['y_mm'] - key['y_mm']) < .001]
            assert len(hits) == 1, key
    native = {'document': doc.name, 'version': doc.dataFile.versionNumber, 'Fusion': m.app.version,
              'parameters': {p.name: {'expression': p.expression, 'value_internal_cm_or_rad': p.value} for p in m.d.userParameters},
              'keys': keys, 'front_openings': hole_centres, 'keyed_guide_bores': guide_centres,
              'guide_sketch_fully_constrained': sk.isFullyConstrained,
              'pcb_bbox_mm': m.bbox(m.findp('popcalc_PCB')), 'key_cap_bore_centres_match': True}
    (ROOT / 'hardware/validation/phase27/keyboard-native-current.json').write_text(json.dumps(native, indent=2), encoding='utf8')
    physical = [{'name': o.component.name, 'path': o.fullPathName, 'bbox_mm': m.bbox(o),
                 'body_volumes_mm3': [b.volume * 1000 for b in o.component.bRepBodies]} for o in m.physical()]
    battery = m.findp('Battery_6p5mm')
    rear = m.findp('Rear_Shell')
    pcb = m.findp('popcalc_PCB')
    battery_hits = m.hits([battery, rear, pcb])
    assert len(battery_hits) == 1 and abs(battery_hits[0]['overlap_mm3'] - 1350) < .01, battery_hits
    record = {'document': doc.name, 'lineage': doc.dataFile.id, 'version': doc.dataFile.versionNumber,
              'parameters': m.d.userParameters.count, 'timeline': m.d.timeline.count,
              'errors': m.errors(), 'physical_items': physical, 'bounds_mm': m.bounds(),
              'physical_interferences': m.hits(m.physical()), 'battery_study_interferences': battery_hits,
              'battery_study_bbox_mm': m.bbox(battery), 'pcb_bbox_mm': m.bbox(pcb),
              'fuse_bbox_mm': m.bbox(m.findp('F1_045102')),
              'note': 'Nominal selected physical scope excludes candidate/unqualified overlapping envelopes; explicit pack study checked separately.'}
    assert not record['physical_interferences']
    assert not doc.isModified
    name='current-native-audit.json' if m.d.userParameters.count==188 else 'final-native-audit.json'
    (OUT / 'reports'/name).write_text(json.dumps(record, indent=2), encoding='utf8')
    print(json.dumps({k: v for k, v in record.items() if k not in ['physical_items']}))
