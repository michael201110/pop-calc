"""Native Fusion specimens for the unresolved short guide-fastening joint.

Does not alter the calculator or adopt the proposed NBK screw. The specimens
reproduce its actual available depth; a successful CAD fit is not thread strength.
Outputs go to the SD card. Run only while the saved existing calculator is active.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT = Path(r'D:/popcalc-offload/phase27-guide-retention')
sys.path.insert(0, str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power, JOIN, CUT


def record_component(m, occurrence, stem):
    c = occurrence.component
    step = OUT/(stem+'.step')
    stl = OUT/(stem+'.stl')
    assert m.d.exportManager.execute(m.d.exportManager.createSTEPExportOptions(str(step), c))
    opt = m.d.exportManager.createSTLExportOptions(c, str(stl))
    opt.isBinaryFormat = True
    opt.unitType = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    opt.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    assert m.d.exportManager.execute(opt)
    boxes = [b.boundingBox for b in c.bRepBodies]
    local = [min(getattr(b.minPoint, k) for b in boxes)*10 for k in 'xyz'] + [
        max(getattr(b.maxPoint, k) for b in boxes)*10 for k in 'xyz']
    return {'component': c.name, 'component_bounds_mm': local, 'assembly_bounds_mm': m.bbox(occurrence),
            'volume_mm3': sum(b.volume*1000 for b in c.bRepBodies),
            'step': str(step), 'stl': str(stl),
            'step_sha256': hashlib.sha256(step.read_bytes()).hexdigest(),
            'stl_sha256': hashlib.sha256(stl.read_bytes()).hexdigest()}


def run(_context: str):
    source = Power()
    original = source.app.activeDocument
    assert original.dataFile.name == 'pop!calc' and not original.isModified
    assert source.d.userParameters.count == 195 and source.d.timeline.count == 1526
    assert not source.errors(), source.errors()
    pcb = source.bbox(source.findp('popcalc_PCB'))
    copied = {n: source.n(n) for n in ['front_face_z', 'front_skin', 'guide_plate_z', 'guide_plate_depth']}
    assert abs(copied['front_face_z']-.6)<1e-6
    assert abs(copied['guide_plate_z']-2.3)<1e-6
    assert abs(copied['guide_plate_depth']-.8)<1e-6
    OUT.mkdir(parents=True, exist_ok=True)
    native = OUT/'popcalc_guide_retention_fit.f3d'
    assert not native.exists(), 'Preserve prior specimen exports before rebuilding'
    protected = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in
                 [ROOT/'hardware/popcalc.kicad_pcb', ROOT/'hardware/popcalc.kicad_sch']}
    original_version = original.dataFile.versionNumber
    source_meta = {'document': original.name, 'lineage': original.dataFile.id,
                   'version': original_version, 'parameters': source.d.userParameters.count,
                   'timeline': source.d.timeline.count, 'copied_mm': copied, 'pcb_bbox_mm': pcb}
    (OUT/'source.json').write_text(json.dumps(source_meta, indent=2), encoding='utf8')
    doc = source.app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    m = Power()
    for n, v in copied.items():
        m.param(n, f'{v} mm', 'Measured source model; not a new calculator dimension')
    for n, v, note in [
        ('boss_outer', '3.2 mm', 'Proposed support diameter, not qualified strength'),
        ('pilot_size', '.95 mm', 'Centre specimen; tap/drill/printed bore must be measured'),
        ('pilot_delta', '.1 mm', 'Other specimens use plus/minus this diameter'),
        ('guide_clearance', '1.4 mm', 'Existing four locating-bore diameter'),
        ('collar_outer', '2.2 mm', 'Proposed local collar; not adopted on product'),
        ('collar_extra', '.7 mm', 'Raises bearing seat without moving the guide or keys'),
        ('screw_length', '2 mm', 'NBK SNZ-M1.2-2-TZB nominal, not approved'),
        ('screw_major', '1.2 mm', 'Nominal thread envelope; no thread model'),
        ('screw_head_diameter', '1.8 mm', 'NBK nominal only, not tolerance maximum'),
        ('screw_head_height', '.5 mm', 'NBK nominal only, not tolerance maximum'),
        ('length_plus_study', '.1 mm', 'ASSUMED screening bound; obtain supplier length tolerance'),
        ('head_plus_study', '.15 mm', 'ASSUMED height bound; obtain supplier tolerance'),
        ('pcb_front_datum', f'{pcb[2]} mm', 'Actual imported substrate face; copper/switch datum unresolved'),
    ]:
        m.param(n, v, note)
    m.param('skin_back', 'front_face_z+front_skin', 'Preserve complete existing nominal front skin')
    m.param('seat_z', 'guide_plate_z+guide_plate_depth+collar_extra', 'Proposed bearing seat')
    parts = []
    assembled = []
    def placed_component(name, x, y):
        # Creation-time transforms survive parameter recomputation. Applying
        # overrides after creation reset several early specimens to the origin.
        mat=adsk.core.Matrix3D.create()
        mat.translation=adsk.core.Vector3D.create(x/10,y/10,0)
        oc=m.root.occurrences.addNewComponent(mat)
        oc.component.name=name
        return oc
    for i in range(3):
        delta = i-1
        pilot = f'pilot_size+({delta})*pilot_delta'
        base = placed_component(f'BASE_{i+1}_PILOT_{m.n(pilot):.2f}mm_TAP_AND_PULL_TEST',i*18,0)
        c = base.component
        m.box(c, 0, 0, 'front_face_z', 12, 12, 'front_skin', name='Unthinned source front skin')
        m.cylinder_z(c, 6, 6, 'skin_back', 'boss_outer', 'guide_plate_z-skin_back', JOIN,
                     'Short support boss reproducing available product depth')
        m.cylinder_z(c, 6, 6, 'skin_back', pilot, 'guide_plate_z-skin_back+.01 mm', CUT,
                     'Blind pilot; no preformed thread or self-tapping assumption')
        # Count bores are through the outer coupon margin, not the joint or skin under its pilot.
        for mark in range(i+1):
            m.cylinder_z(c, 1.5+mark*1.5, 1.5, 'front_face_z', .6, 'front_skin', CUT, 'Specimen identifier')
        cap = placed_component(f'GUIDE_{i+1}_RAISED_SEAT_TEST_ONLY',i*18,16)
        c = cap.component
        m.box(c, 0, 0, 'guide_plate_z', 12, 12, 'guide_plate_depth', name='Actual guide thickness')
        m.cylinder_z(c, 6, 6, 'guide_plate_z+guide_plate_depth', 'collar_outer', 'collar_extra', JOIN,
                     'Candidate raised bearing seat')
        m.cylinder_z(c, 6, 6, 'guide_plate_z', 'guide_clearance', 'guide_plate_depth+collar_extra', CUT,
                     'Actual existing guide-bore clearance')
        parts.extend([(base, f'base-{i+1}'), (cap, f'guide-{i+1}')])
        assembled.append({'pilot_mm': m.n(pilot), 'base':base, 'cap':cap})
    if m.d.snapshots.hasPendingSnapshot:
        m.d.snapshots.add()
    assert m.d.computeAll() and not m.errors(), m.errors()
    baseline = [sum(b.volume for b in p[0].component.bRepBodies)*1000 for p in parts]
    m.d.userParameters.itemByName('pilot_delta').expression = '.12 mm'
    assert m.d.computeAll() and not m.errors()
    changed = [sum(b.volume for b in p[0].component.bRepBodies)*1000 for p in parts]
    assert changed[0]>baseline[0] and abs(changed[2]-baseline[2])<1e-6 and changed[4]<baseline[4]
    m.d.userParameters.itemByName('pilot_delta').expression = '.1 mm'
    assert m.d.computeAll() and not m.errors()
    for i,entry in enumerate(assembled):
        assert abs(m.bbox(entry['base'])[0]-i*18)<1e-6
        assert abs(m.bbox(entry['cap'])[1]-16)<1e-6
    records = [record_component(m, oc, stem) for oc, stem in parts]
    assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(native)))
    nominal_tip = m.n('seat_z-screw_length')
    report = {'source':source_meta, 'native':str(native),
              'native_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),
              'parameters':m.d.userParameters.count, 'timeline':m.d.timeline.count,
              'parts':records, 'parameter_sensitivity_test':{'before_volumes_mm3':baseline,'changed_volumes_mm3':changed,'restored':True},
              'candidate':'NBK SNZ-M1.2-2-TZB; UNAPPROVED',
              'manufacturer_source':'https://static.nbk1560.com/images/en/product/miniaturescrew/SNZ-TZB/SNZ-TZB_1.pdf',
              'nominal_seat_z_mm':m.n('seat_z'), 'nominal_tip_z_mm':nominal_tip,
              'nominal_major_envelope_engagement_mm':m.n('guide_plate_z')-nominal_tip,
              'assumed_longest_tip_floor_margin_mm':m.n('seat_z-screw_length-length_plus_study-skin_back'),
              'nominal_head_substrate_gap_mm':m.n('pcb_front_datum-seat_z-screw_head_height'),
              'assumed_tallest_head_substrate_gap_mm':m.n('pcb_front_datum-seat_z-screw_head_height-head_plus_study'),
              'actual_thread_engagement_proven':False,'physical_tested':False,
              'product_modified':False, 'production_part_adopted':False,
              'decision':'Only0.5mm nominal thread-major overlap, less after tip/chamfer. NOT a validated retention solution. Test tapped process specimens before changing product.',
              'limits':['Supplier screw tolerances, underhead radius and actual tool nose unverified',
                        'Nominal0.5mm is only two M1.2x0.25 pitches; not two proven fully formed threads',
                        'Do not apply supplier0.05Nm screw limit as a plastic joint torque',
                        'Thread pullout, repeated servicing and guide hard-stop load require physical tests',
                        'Coupon square base omits nearby keys/edge support; it tests the local joint only']}
    (OUT/'report.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    original.activate()
    doc.close(False)
    assert not original.isModified and original.dataFile.versionNumber==original_version
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in protected.items())
    print(json.dumps({k:v for k,v in report.items() if k not in ['parts','parameter_sensitivity_test','source']}))
