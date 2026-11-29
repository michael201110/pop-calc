"""Add removable, rear-locked keyed-guide keepers to the existing calculator.

One-shot from saved v10. No short tapped thread, PCB move, key change or battery
compression. Slot fits and0.04mm combined guide play are provisional and need
process/switch-stack tests. This is a prototype mechanical provision, not release.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-keepers')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power, JOIN, CUT


def signature(m,o):
    return {'path':o.fullPathName,'name':o.component.name,'bounds_mm':m.bbox(o),
            'volumes_mm3':[b.volume*1000 for b in o.component.bRepBodies]}


def run(_context: str):
    m=Power();d=m.d;doc=m.app.activeDocument
    assert doc.dataFile.name=='pop!calc' and doc.dataFile.versionNumber==10
    assert d.userParameters.count==195 and d.timeline.count==1526
    assert not m.errors(),m.errors()
    assert abs(m.n('guide_plate_z')-2.3)<1e-6
    assert abs(m.n('guide_plate_depth')-.8)<1e-6
    assert abs(m.n('body_width')-95)<1e-6
    protected=json.loads((ROOT/'hardware/validation/phase27-current/source-before.json').read_text(encoding='utf8'))
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in protected.items())
    OUT.mkdir(parents=True,exist_ok=True)
    before=[signature(m,o) for o in m.physical()]
    assert len(before)==91
    params={p.name:p.expression for p in d.userParameters}
    backup=OUT/'popcalc_v10_before_guide_keepers.f3d'
    if backup.exists():
        previous=json.loads((OUT/'before.json').read_text(encoding='utf8'))
        assert previous['parameters']==params and previous['physical']==before
    else:
        assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(backup)))
        (OUT/'before.json').write_text(json.dumps({'document':doc.name,'version':doc.dataFile.versionNumber,
             'parameters':params,'physical':before,'protected':protected},indent=2),encoding='utf8')
    for n,e,note in [
        ('guide_keeper_contact_gap','.02 mm','PROVISIONAL finished fit; not a printer capability claim'),
        ('guide_keeper_depth','.6 mm','Removable custom blade; material/strength/process unqualified'),
        ('guide_keeper_vertical_gap','.02 mm','Per-side slot fit; finishing/coupon required'),
        ('guide_keeper_side_gap','.1 mm','Per-side lateral running gap; unqualified'),
        ('guide_keeper_overlap','1 mm','Positive blade overlap beyond guide side edge'),
        ('guide_keeper_roof','.6 mm','Channel roof nominal material; process/strength test required'),
        ('guide_keeper_blade_bottom','guide_plate_z+guide_plate_depth+guide_keeper_contact_gap','Retain existing guide position'),
        ('guide_keeper_slot_bottom','guide_keeper_blade_bottom-guide_keeper_vertical_gap','Front channel floor'),
        ('guide_keeper_slot_top','guide_keeper_blade_bottom+guide_keeper_depth+guide_keeper_vertical_gap','Front channel ceiling'),
        ('guide_keeper_roof_top','guide_keeper_slot_top+guide_keeper_roof','Below the unchanged PCB'),
        ('guide_keeper_lock_shoulder','guide_keeper_roof_top+.1 mm','Rear locking shoulder clears front roof'),
        ('guide_keeper_lock_tip','guide_keeper_blade_bottom+.1 mm','Rear pin enters keeper through-window'),
        ('guide_keeper_release','4 mm','Inward release stroke after rear and PCB removed'),
    ]:
        m.param(n,e,note)
    front=m.findp('Front_Shell').component
    rear=m.findp('Rear_Shell').component
    left_component=right_component=None
    keeper_occurrences=[]
    for side in ['LEFT','RIGHT']:
        mirror=side=='RIGHT'
        def xx(x,width):
            return f'body_width-({m.scalar(x)})-({m.scalar(width)})' if mirror else m.scalar(x)
        for i,y in enumerate([75,116,164]):
            # Exact channels are part of the existing front shell, not a second
            # enclosure. They end0.2mm outside the unchanged guide side edge.
            m.box(front,xx(1.2,4.6),y-2,'front_face_z+front_skin',4.6,4,
                  'guide_keeper_roof_top-front_face_z-front_skin',JOIN,
                  f'P27 {side} guide keeper channel support {i+1}')
            m.box(front,xx(2,3.9),f'{y} mm-1.2 mm-guide_keeper_side_gap','guide_keeper_slot_bottom',
                  3.9,'2.4 mm+2*guide_keeper_side_gap','guide_keeper_slot_top-guide_keeper_slot_bottom',CUT,
                  f'P27 {side} open inward blade slot {i+1}')
            m.box(front,xx(3.3,1.4),y-.8,'guide_keeper_slot_bottom',1.4,1.6,
                  'guide_keeper_roof_top-guide_keeper_slot_bottom+.01 mm',CUT,
                  f'P27 {side} rear lock pin through roof {i+1}')
            # Rear backbone stays outside PCB X5..90. Its lower narrow pin
            # drops through the existing front channel and the removable blade.
            m.box(rear,xx(1.2,3.3),y-1.2,'guide_keeper_lock_shoulder',3.3,2.4,
                  'body_depth-rear_skin-guide_keeper_lock_shoulder',JOIN,
                  f'P27 {side} rear-captured guide lock spine {i+1}')
            m.box(rear,xx(3.5,1),y-.7,'guide_keeper_lock_tip',1,1.4,
                  'guide_keeper_lock_shoulder-guide_keeper_lock_tip',JOIN,
                  f'P27 {side} removable guide lock pin {i+1}')
            if i==0:
                oc=m.root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
                c=oc.component
                c.name=f'P27_{side}_REMOVABLE_GUIDE_KEEPER_PROCESS_UNQUALIFIED'
                m.box(c,xx(2.1,'3.9 mm+guide_keeper_overlap'),y-1.2,'guide_keeper_blade_bottom',
                      '3.9 mm+guide_keeper_overlap',2.4,'guide_keeper_depth',name='P27 custom flat guide keeper')
                m.box(c,xx(3.4,1.2),y-.8,'guide_keeper_blade_bottom',1.2,1.6,'guide_keeper_depth',CUT,
                      'P27 rear-lock window; no PCB hole')
                if mirror:right_component=c
                else:left_component=c
            else:
                mt=adsk.core.Matrix3D.create()
                mt.translation=adsk.core.Vector3D.create(0,(y-75)/10,0)
                oc=m.root.occurrences.addExistingComponent(right_component if mirror else left_component,mt)
            oc.attributes.add('Phase27','guide_keeper_side',side)
            oc.attributes.add('Phase27','guide_keeper_y',str(y))
            keeper_occurrences.append(oc)
    assert d.computeAll() and not m.errors(),m.errors()
    assert len(m.physical())==97
    old={r['path']:r for r in before}
    changed=[]
    for o in m.physical():
        if o.fullPathName not in old:
            assert o.component.name.startswith('P27_')
            continue
        new=signature(m,o);prior=old[o.fullPathName]
        if any(abs(a-b)>1e-5 for a,b in zip(new['bounds_mm'],prior['bounds_mm'])) or any(
                abs(a-b)>1e-5 for a,b in zip(new['volumes_mm3'],prior['volumes_mm3'])):
            changed.append(o.component.name)
    assert set(changed)=={'Front_Shell','Rear_Shell'},changed
    hits=m.hits(m.physical())
    assert not hits,hits
    for i,oc in enumerate(keeper_occurrences):
        inp=m.root.asBuiltJoints.createInput(oc,m.findp('Front_Shell'),None)
        inp.setAsRigidJointMotion()
        m.root.asBuiltJoints.add(inp).name=f'P27 installed guide keeper {i+1}; release rear and PCB before service'
    assert not m.errors(),m.errors()
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in protected.items())
    assert max(abs(a-b) for a,b in zip(m.bounds(),[0,0,0,95,180,14]))<1e-5,m.bounds()
    native=OUT/'popcalc_with_guide_keepers_candidate.f3d'
    assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(native)))
    report={'source_version':10,'source_backup':str(backup),'candidate_native':str(native),
            'candidate_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),
            'parameters':d.userParameters.count,'timeline':d.timeline.count,'physical_parts':97,
            'changed_existing_parts':changed,'other_89_existing_parts_unchanged':True,
            'keepers':len(keeper_occurrences),'keeper_station_y_mm':[75,116,164],
            'nominal_static_interferences':hits,'feature_errors_warnings':m.errors(),
            'nominal_contact_gap_mm':m.n('guide_keeper_contact_gap'),
            'nominal_slot_vertical_gap_mm':m.n('guide_keeper_vertical_gap'),
            'maximum_geometric_freeplay_mm':m.n('guide_keeper_contact_gap+guide_keeper_vertical_gap'),
            'nominal_old_key_stop_mm':m.n('key_travel'),
            'nominal_stop_plus_rigid_guide_freeplay_mm':m.n('key_travel+guide_keeper_contact_gap+guide_keeper_vertical_gap'),
            'minimum_lock_spine_to_pcb_side_mm':.5,'nominal_roof_to_substrate_mm':5.045-m.n('guide_keeper_roof_top'),
            'physical_tested':False,'pcb_modified':False,'new_electrical_parts':False,
            'status':'Prototype mechanical provision; motion/service and process qualification pending',
            'limits':['No material, strength, fatigue, slot finishing or manufacturing tolerance qualification',
                      'Guide stop can acquire0.04mm nominal rigid freeplay; actual switch overtravel must be established',
                      'Blade removal requires rear cover and PCB removed; verify exact-solid paths before adoption',
                      'Battery conflict,44switch XY differences and actual switch seating tolerances remain open']}
    (OUT/'construction.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report))
