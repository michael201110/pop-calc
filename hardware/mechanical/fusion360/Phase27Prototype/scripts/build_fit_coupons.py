"""Small native Fusion process coupons, not a replacement calculator design.

Uses the verified current assembly dimensions. No material/process qualification
is implied; these specimens enable measurements before expensive complete parts.
"""
import sys
import json
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype'
sys.path.insert(0, str(ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power, V, CUT


def bbox(component):
    boxes = [b.boundingBox for b in component.bRepBodies]
    return [min(getattr(b.minPoint, k) for b in boxes) * 10 for k in 'xyz'] + [
        max(getattr(b.maxPoint, k) for b in boxes) * 10 for k in 'xyz']


def run(_context: str):
    source = Power()
    original = source.app.activeDocument
    assert original.dataFile.name == 'pop!calc' and not original.isModified
    copied = {k: source.n(k) for k in ['guide_slot_width', 'guide_slot_height', 'guide_slot_corner',
                                      'key_stem_flat_width', 'key_stem_diameter', 'diameter_SCIENCE',
                                      'guide_plate_depth', 'key_radial_clearance']}
    (OUT/'reports/coupon-progress.json').write_text(json.dumps({'stage':'source read','copied':copied}))
    doc = source.app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    m = Power()
    (OUT/'reports/coupon-progress.json').write_text(json.dumps({'stage':'document created','name':m.app.activeDocument.name}))
    for name, value in copied.items():
        m.param(name, f'{value} mm', 'Copied from existing pop!calc v3; process coupon only')
    for name, value, note in [
        ('coupon_delta', '.05 mm', 'Increment in per-side guide clearance; no process rating'),
        ('coupon_plate_depth', '1 mm', 'Process specimen thickness, not a changed product guide'),
        ('coupon_front_depth', '1 mm', 'Current front skin nominal thickness'),
        ('dummy_width', '50 mm', 'Nominal reservation only, not finished pack selection'),
        ('dummy_height', '90 mm', 'Nominal reservation only, not finished pack selection'),
        ('dummy_depth', '6.2 mm', '13.2 rear inner - 6.6 nominal PCB - 0.2 each-side study gaps'),
    ]:
        m.param(name, value, note)
    parts = []
    (OUT/'reports/coupon-progress.json').write_text(json.dumps({'stage':'parameters created','params':[p.name for p in m.d.userParameters]}))
    for i in range(5):
        delta = i - 2
        oc = m.group(f'GUIDE_{i+1}_DELTA_{delta:+d}_MEASURE_BEFORE_USE')
        c = oc.component
        m.box(c, 0, 0, 0, 8, 8, 'coupon_plate_depth', name='Process plate')
        width = f'guide_slot_width{delta*2:+d}*coupon_delta'
        height = f'guide_slot_height{delta*2:+d}*coupon_delta'
        (OUT/'reports/coupon-progress.json').write_text(json.dumps({'stage':'plate created','index':i,'width':width,'height':height}))
        m.box(c, f'4 mm-({width})/2', f'4 mm-({height})/2', 0,
              width, height, 'coupon_plate_depth', CUT, 'Driven keyed opening')
        edges = adsk.core.ObjectCollection.create()
        for e in c.bRepBodies.item(0).edges:
            bb = e.boundingBox
            if adsk.core.Line3D.cast(e.geometry) and abs((bb.maxPoint.z-bb.minPoint.z)*10-1) < .001:
                if 2 < bb.minPoint.x*10 < 6 and 2 < bb.minPoint.y*10 < 6:
                    edges.add(e)
        assert edges.count == 4
        fi = c.features.filletFeatures.createInput()
        fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, V('guide_slot_corner'), False)
        c.features.filletFeatures.add(fi).name = 'Actual guide corner radius'
        # Identification bores along one edge: count 1..5, outside sliding fit.
        for mark in range(i+1):
            m.cylinder_z(c, 1.2+mark*1.2, 1, 0, .6, 'coupon_plate_depth', CUT, 'Count identifier')
        parts.append((oc, {'kind': 'keyed-guide coupon', 'identifier_bores': i+1,
                           'guide_width_mm': m.n(width), 'guide_height_mm': m.n(height),
                           'corner_radius_mm': m.n('guide_slot_corner')}))
    oc = m.group('FRONT_SCIENCE_HOLE_LADDER_GAPS_0P10_TO_0P30')
    c = oc.component
    m.box(c, 0, 12, 0, 65, 14, 'coupon_front_depth', name='Front hole process ladder')
    for i in range(5):
        m.cylinder_z(c, 6.5+i*13, 19, 0, f'diameter_SCIENCE+2*({.1+i*.05} mm)',
                     'coupon_front_depth', CUT, 'Left-to-right increasing circular running gap')
    parts.append((oc, {'kind': 'front circular-hole coupon', 'left_to_right_radial_gap_mm': [.1,.15,.2,.25,.3],
                       'cap_nominal_diameter_mm': copied['diameter_SCIENCE']}))
    oc = m.group('INERT_50X90X6P2_PACK_SIZING_DUMMY_NOT_A_BATTERY')
    m.box(oc.component, 75, 0, 0, 'dummy_width', 'dummy_height', 'dummy_depth',
          name='Inert sizing block; no cell/PCM/swelling/polarity implication')
    parts.append((oc, {'kind': 'inert pack sizing dummy', 'not_a_selected_battery': True}))
    # Lay out the five independent guide specimens instead of stacking them.
    # Part exports remain in each component's original local coordinates.
    for i, (guide, _) in enumerate(parts[:5]):
        transform=adsk.core.Matrix3D.create()
        transform.translation=adsk.core.Vector3D.create(i*1.2,0,0)
        guide.transform2=transform
    if m.d.snapshots.hasPendingSnapshot:
        m.d.snapshots.add()
    assert m.d.computeAll()
    assert not m.errors(), m.errors()
    # Demonstrate a driving parameter change, then restore and validate.
    param = m.d.userParameters.itemByName('coupon_delta')
    param.expression = '.06 mm'
    assert m.d.computeAll()
    first = parts[0][0].component
    last = parts[4][0].component
    assert not m.errors(), m.errors()
    sensitivity = {'delta_mm': .06, 'first_width_mm': m.n('guide_slot_width-4*coupon_delta'),
                   'last_width_mm': m.n('guide_slot_width+4*coupon_delta'),
                   'first_volume_mm3': first.bRepBodies.item(0).volume*1000,
                   'last_volume_mm3': last.bRepBodies.item(0).volume*1000}
    param.expression = '.05 mm'
    assert m.d.computeAll() and not m.errors()
    records = []
    for oc, info in parts:
        c = oc.component
        name = c.name.replace('+','plus').replace('-','minus')
        step = OUT / 'exports/step' / (name+'.step')
        stl = OUT / 'exports/print-fit' / (name+'.stl')
        ex = m.d.exportManager
        assert ex.execute(ex.createSTEPExportOptions(str(step), c))
        opts = ex.createSTLExportOptions(c, str(stl))
        opts.isBinaryFormat = True
        opts.unitType = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        opts.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        assert ex.execute(opts)
        records.append({**info, 'part': c.name, 'quantity': 1,
                        'component_bounds_mm': bbox(c), 'bodies': c.bRepBodies.count,
                        'step': str(step.relative_to(ROOT)), 'stl': str(stl.relative_to(ROOT)),
                        'status': 'PROCESS COUPON ONLY; NOT A QUALIFIED PRODUCT PART'})
    vp=m.app.activeViewport
    ca=vp.camera;ca.isPerspective=False;ca.eye=adsk.core.Point3D.create(6,4,-30)
    ca.target=adsk.core.Point3D.create(6,4,0);ca.upVector=adsk.core.Vector3D.create(0,1,0);ca.isFitView=True
    vp.camera=ca;adsk.doEvents()
    assert vp.saveAsImageFile(str(OUT/'views/process-coupons.png'),1400,1000)
    native = OUT/'native/popcalc_phase27_fit_coupons.f3d'
    assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(native)))
    report={'source_document': original.name, 'source_version': original.dataFile.versionNumber,
            'source_dimensions_mm': copied, 'parameters': m.d.userParameters.count,
            'timeline': m.d.timeline.count, 'parts': records, 'parameter_change_test': sensitivity,
            'native': str(native.relative_to(ROOT)), 'physical_tested': False}
    (OUT/'reports/fit-coupons.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    original.activate()
    doc.close(False)
    assert not original.isModified
    print(json.dumps({'coupon_parts':len(records),'parameters':report['parameters'],'native':str(native),
                      'calculator_modified':original.isModified}))
