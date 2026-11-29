"""Export current Fusion solids without modifying calculator geometry.

All outputs are fit studies. Unselected purchased envelopes are deliberately
excluded from printable parts, and no manufacturing release is implied.
"""
import sys
import json
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype'
sys.path.insert(0, str(ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power

PARTS = [
    ('front-shell', 'Front_Shell', 1), ('rear-shell', 'Rear_Shell', 1),
    ('keyed-guide', 'P26_KEYED_GUIDE', 1),
    ('science-keycap', 'KEYCAP_SCIENCE_FAMILY', 29),
    ('numeric-keycap', 'KEYCAP_NUMERIC_FAMILY', 20),
    ('display-bezel', 'Removable_Bezel', 1),
    ('battery-side-retention', 'Battery_SIDE_RETENTION', 1),
    ('camera-support-frame', '01_support_frame', 1),
    ('camera-carriage', '03_moving_carriage', 1),
    ('camera-head-bracket-and-cap', '07_removable_camera_bracket', 1),
    ('camera-motor-bracket', '08_motor_mount_bracket', 1),
    ('camera-top-stop', '11_upper_mechanical_stop', 1),
    ('camera-bottom-stop', '12_lower_mechanical_stop', 1),
    ('camera-fixed-flex-base', '13_fixed_flex_clamp_base', 1),
    ('camera-fixed-flex-cap', '14_fixed_flex_clamp_cap', 1),
    ('camera-moving-flex-base', '13_moving_flex_clamp_base', 1),
    ('camera-moving-flex-cap', '14_moving_flex_clamp_cap', 1),
    ('camera-end-keeper', '19_removable_CAMERA_END_KEEPER', 1),
    ('camera-motor-cap', '20_removable_MOTOR_CAP', 1),
    ('power-cap-and-plunger', 'P26C_POWER_CAP_AND', 1),
    ('power-guide', 'P26C_POWER_GUIDE', 1),
    ('power-inner-retainer', 'P26C_POWER_REMOVABLE_INNER', 1),
    ('power-capture-fork', 'P26C_POWER_REMOVABLE_CAPTURE_FORK', 1),
    ('power-capture-gate', 'P26C_POWER_REMOVABLE_CAPTURE_GATE', 1),
]


def component_bounds(component):
    boxes = [b.boundingBox for b in component.bRepBodies]
    return [min(getattr(b.minPoint, k) for b in boxes) * 10 for k in 'xyz'] + [
        max(getattr(b.maxPoint, k) for b in boxes) * 10 for k in 'xyz']


def run(_context: str):
    m = Power()
    product = m.app.activeDocument
    assert not product.isModified and product.dataFile.versionNumber >= 4
    # Baseline moved to pop!calc v9: the approved GCT USB4105-GF-A integration
    # (exact reservation envelopes + plug through-wall pass) adds nine timeline
    # features over the v8 fastener-fit baseline of 1517.
    version=(m.d.userParameters.count,m.d.timeline.count)
    assert version in [(195,1526),(208,1640),(217,1706)]
    parts=list(PARTS)
    if version in [(208,1640),(217,1706)]:
        parts += [('left-guide-keeper','P27_LEFT_REMOVABLE_GUIDE_KEEPER',3),
                  ('right-guide-keeper','P27_RIGHT_REMOVABLE_GUIDE_KEEPER',3)]
    records = []
    for stem, prefix, quantity in parts:
        oc = next(o for o in m.physical() if o.component.name.startswith(prefix))
        c = oc.component
        step = OUT / 'exports/step' / (stem + '-FIT-STUDY.step')
        stl = OUT / 'exports/print-fit' / (stem + '-FIT-STUDY.stl')
        e = m.d.exportManager
        assert e.execute(e.createSTEPExportOptions(str(step), c))
        opts = e.createSTLExportOptions(c, str(stl))
        opts.isBinaryFormat = True
        opts.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        opts.unitType = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        assert e.execute(opts)
        records.append({'part': c.name, 'quantity': quantity, 'step': str(step.relative_to(ROOT)),
                        'stl': str(stl.relative_to(ROOT)), 'component_bounds_mm': component_bounds(c),
                        'bodies': c.bRepBodies.count,
                        'status': 'FIT STUDY ONLY; actual components/material/clearance/fastener qualification incomplete'})
        (OUT / 'reports/part-export-progress.json').write_text(json.dumps(records, indent=2), encoding='utf8')
    native = OUT / 'native/popcalc_phase27_review.f3d'
    native.parent.mkdir(exist_ok=True)
    assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(native)))
    canonical = ROOT / 'hardware/mechanical/fusion360/Phase26Prototype/native/popcalc_phase26_prototype.f3d'
    assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(canonical)))
    assert not product.isModified
    report = {'document': product.name, 'version': product.dataFile.versionNumber, 'lineage': product.dataFile.id,
              'parameters': m.d.userParameters.count, 'timeline': m.d.timeline.count,
              'native': str(native.relative_to(ROOT)), 'canonical_native': str(canonical.relative_to(ROOT)), 'parts': records,
              'no_calculator_geometry_changed': True, 'manufacturing_release': False}
    (OUT / 'reports/current-exports.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(json.dumps({'parts_exported': len(records), 'native': str(native), 'modified': product.isModified}))
