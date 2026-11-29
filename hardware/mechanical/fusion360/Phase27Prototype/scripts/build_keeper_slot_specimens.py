"""Native Fusion process specimens of the saved v12 keeper/channel geometry.

Never changes the calculator. The wider slots are comparative specimens, not
approved product clearances or printer capability claims.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT = Path(r'D:/popcalc-offload/phase27-v12-keeper-specimens')
sys.path.insert(0, str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power, JOIN, CUT


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def same_shape(tmp, a, b):
    for first, second in [(a, b), (b, a)]:
        delta = tmp.copy(first)
        assert tmp.booleanOperation(delta, second, adsk.fusion.BooleanTypes.DifferenceBooleanType)
        assert delta.faces.count == 0, (delta.faces.count, delta.volume*1000)


def run(_context: str):
    source = Power(); original = source.app.activeDocument
    assert original.dataFile.versionNumber == 12 and not original.isModified
    manifest = json.loads((ROOT/'hardware/mechanical/fusion360/Phase27Prototype/reports/current-exports.json').read_text())
    assert original.dataFile.id == manifest['lineage']
    assert source.d.userParameters.count == 217 and source.d.timeline.count == 1706
    assert not source.errors(), source.errors()
    OUT.mkdir(parents=True, exist_ok=True)
    native = OUT/'v12-keeper-slot-process-specimens.f3d'
    assert not native.exists(), 'Keep prior specimen evidence; do not overwrite'
    protected = {p: digest(ROOT/p) for p in ['hardware/popcalc.kicad_pcb', manifest['native'], manifest['canonical_native']]}
    before_params = {p.name: p.expression for p in source.d.userParameters}
    dimensions = {p.name: p.value*10 for p in source.d.userParameters
                  if p.name.startswith('guide_keeper_') or p.name in ['front_face_z', 'front_skin']}
    tmp = adsk.fusion.TemporaryBRepManager.get()
    front = source.findp('Front_Shell')
    keeper = source.findp('P27_LEFT_REMOVABLE_GUIDE_KEEPER')
    source_blade = tmp.copy(keeper.component.bRepBodies.item(0).createForAssemblyContext(keeper))
    shift = adsk.core.Matrix3D.create()
    shift.translation = adsk.core.Vector3D.create(0, -7.5, 0)
    assert tmp.transform(source_blade, shift)
    source_channel = tmp.copy(front.component.bRepBodies.item(0).createForAssemblyContext(front))
    assert tmp.transform(source_channel, shift)
    # Inspect just the actual channel support above the intact front skin.
    crop = tmp.createBox(adsk.core.OrientedBoundingBox3D.create(
        adsk.core.Point3D.create(.35, 0, (1.6+dimensions['guide_keeper_roof_top'])/20),
        adsk.core.Vector3D.create(1,0,0), adsk.core.Vector3D.create(0,1,0),
        .46, dimensions['guide_keeper_support_y']/10,
        (dimensions['guide_keeper_roof_top']-1.6)/10))
    assert tmp.booleanOperation(source_channel, crop, adsk.fusion.BooleanTypes.IntersectionBooleanType)
    source_meta = {'lineage': original.dataFile.id, 'version': 12, 'parameters': 217,
                   'timeline': 1706, 'review_sha256': protected[manifest['native']],
                   'copied_dimensions_mm': dimensions, 'source_parameters': before_params}
    doc = source.app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    m = Power()
    for name, value in dimensions.items():
        m.param(name, f'{value:.12g} mm', 'Measured saved v12 source; specimen only')
    m.param('fit_gap', '.02 mm', 'Per-side vertical gap; comparative process specimen, not approved product fit')
    parts = []
    def occurrence(name, x, y):
        mat = adsk.core.Matrix3D.create()
        mat.translation = adsk.core.Vector3D.create(x/10, y/10, 0)
        o = m.root.occurrences.addNewComponent(mat); o.component.name = name
        return o
    for i, gap in enumerate([.02, .1, .2]):
        prefix = f'specimen_{i+1}'
        m.param(prefix+'_gap', f'{gap} mm' if i else 'fit_gap', 'Per-side vertical channel clearance')
        m.param(prefix+'_floor', f'guide_keeper_blade_bottom-{prefix}_gap', 'Slot lower face')
        m.param(prefix+'_ceiling', f'guide_keeper_blade_bottom+guide_keeper_depth+{prefix}_gap', 'Slot upper face')
        # Hold the existing roof thickness while deliberately widening only
        # the slot in this local specimen, not in the production enclosure.
        top = f'{prefix}_ceiling+guide_keeper_roof'
        oc = occurrence(f'CHANNEL_{i+1}_GAP_{gap:.2f}mm_PER_SIDE', i*16, 0)
        c = oc.component
        m.box(c, 0, -4, 'front_face_z', 10, 8, 'front_skin', name='Source skin thickness; enlarged local test base')
        m.box(c, 1.2, '-guide_keeper_support_y/2', 'front_face_z+front_skin', 4.6,
              'guide_keeper_support_y', f'{top}-front_face_z-front_skin', JOIN, 'Source channel support')
        m.box(c, 2, '-guide_keeper_channel_y/2', prefix+'_floor', 3.9,
              'guide_keeper_channel_y', f'{prefix}_ceiling-{prefix}_floor', CUT, 'Editable vertical slot')
        m.box(c, 3.3, '-guide_keeper_roof_window_y/2', prefix+'_floor', 1.4,
              'guide_keeper_roof_window_y', f'{top}-{prefix}_floor+.01 mm', CUT, 'Source pin roof opening')
        for mark in range(i+1):
            m.cylinder_z(c, 7+mark*.8, -2, 'front_face_z', .4, 'front_skin', CUT, 'Through marker outside tested channel')
        parts.append((oc, f'channel-{i+1}'))
    blade = occurrence('KEEPER_V12_EXACT_GEOMETRY', 0, 13)
    m.box(blade.component, 2.1, '-guide_keeper_blade_y/2', 'guide_keeper_blade_bottom',
          '3.9 mm+guide_keeper_overlap', 'guide_keeper_blade_y', 'guide_keeper_depth', name='Actual source blade')
    m.box(blade.component, 3.4, '-guide_keeper_window_y/2', 'guide_keeper_blade_bottom',
          1.2, 'guide_keeper_window_y', 'guide_keeper_depth', CUT, 'Actual elongated window')
    parts.append((blade, 'keeper'))
    assert m.d.computeAll() and not m.errors(), m.errors()
    same_shape(tmp, source_blade, blade.component.bRepBodies.item(0))
    candidate = tmp.copy(parts[0][0].component.bRepBodies.item(0))
    assert tmp.booleanOperation(candidate, crop, adsk.fusion.BooleanTypes.IntersectionBooleanType)
    same_shape(tmp, source_channel, candidate)
    volumes = [o.component.bRepBodies.item(0).volume*1000 for o, _ in parts]
    m.d.userParameters.itemByName('fit_gap').expression = '.04 mm'
    assert m.d.computeAll() and not m.errors(), m.errors()
    edited = [o.component.bRepBodies.item(0).volume*1000 for o, _ in parts]
    assert abs(edited[0]-volumes[0]) > .01
    assert all(abs(a-b)<1e-7 for a,b in zip(edited[1:], volumes[1:]))
    m.d.userParameters.itemByName('fit_gap').expression = '.02 mm'
    assert m.d.computeAll() and not m.errors()
    exports = []
    for oc, stem in parts:
        step = OUT/(stem+'.step'); stl = OUT/(stem+'.stl')
        assert m.d.exportManager.execute(m.d.exportManager.createSTEPExportOptions(str(step), oc.component))
        opt = m.d.exportManager.createSTLExportOptions(oc.component, str(stl))
        opt.isBinaryFormat = True; opt.unitType = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        opt.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        assert m.d.exportManager.execute(opt)
        exports.append({'component': oc.component.name, 'step': str(step), 'stl': str(stl),
                        'step_sha256': digest(step), 'stl_sha256': digest(stl),
                        'bounds_mm': m.bbox(oc.component.bRepBodies.item(0)),
                        'volume_mm3': oc.component.bRepBodies.item(0).volume*1000})
    assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(native)))
    report = {'source': source_meta, 'native': str(native), 'native_sha256': digest(native),
              'parameters': m.d.userParameters.count, 'timeline': m.d.timeline.count,
              'parts': exports, 'nominal_channel_crop_exact_difference_empty': True,
              'nominal_keeper_exact_difference_empty': True,
              'parameter_edit_before_mm3': volumes, 'parameter_edit_after_mm3': edited,
              'physical_tested': False, 'production_modified': False,
              'limits': ['Local process coupons omit full case stiffness and multi-station accumulation',
                         'Wider slot increases freeplay; do not adopt without switch-overtravel analysis',
                         'Not a strength, friction, fatigue, retention, thermal or printer qualification',
                         'STL/STEP export axes retained; choose print orientation to match intended product process']}
    (OUT/'construction.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    original.activate(); doc.close(False)
    assert not original.isModified and original.dataFile.versionNumber == 12
    assert {p.name:p.expression for p in source.d.userParameters} == before_params
    assert all(digest(ROOT/p)==h for p,h in protected.items())
    print(json.dumps({'result':'SPECIMENS BUILT IN FUSION; REOPEN PENDING', 'native':str(native),
                      'parts':len(exports), 'parameters':report['parameters'], 'timeline':report['timeline']}))
