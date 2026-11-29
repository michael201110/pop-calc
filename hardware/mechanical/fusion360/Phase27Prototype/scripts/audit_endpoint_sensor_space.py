"""Read-only native package-space test, not sensor selection or magnetic proof.

Four unapproved Hall package-envelope trials; no components or PCB are moved.
Rigid camera motion is probed with temporary BReps and checked joint membership.
"""
import hashlib
import json
import math
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-endpoint-space')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power

TRIALS=[
 ('PCB_UPPER_TRIAL',[85.5,14,6.555,88.14,17.54,7.825]),
 ('PCB_LOWER_TRIAL',[85.5,26,6.555,88.14,29.54,7.825]),
 ('BRACKET_UPPER_TRIAL',[88.18,10.5,8.3,90.82,14.04,9.57]),
 ('BRACKET_LOWER_TRIAL',[88.18,22.5,8.3,90.82,26.04,9.57])]


def gap(a,b):
    return math.sqrt(sum(max(0,a[i]-b[i+3],b[i]-a[i+3])**2 for i in range(3)))


def run(_context: str):
    m=Power();doc=m.app.activeDocument;d=m.d
    assert doc.dataFile.versionNumber==12 and not doc.isModified
    manifest=json.loads((ROOT/'hardware/mechanical/fusion360/Phase27Prototype/reports/current-exports.json').read_text())
    assert doc.dataFile.id==manifest['lineage'] and d.userParameters.count==217 and d.timeline.count==1706
    assert m.n('lift_position')==0 and not m.errors(),m.errors()
    tmp=adsk.fusion.TemporaryBRepManager.get()
    moving={'03_moving_carriage'}
    rigid=[]
    for j in m.camera().asBuiltJoints:
        if j.jointMotion.jointType==adsk.fusion.JointTypes.RigidJointType:
            rigid.append((j.occurrenceOne.component.name,j.occurrenceTwo.component.name))
    while True:
        prior=set(moving)
        for a,b in rigid:
            if a in moving:moving.add(b)
            if b in moving:moving.add(a)
        if prior==moving:break
    assert '01_support_frame_PROVISIONAL' not in moving
    assert {'03_moving_carriage','05_travelling_nut_UNSELECTED','06_Seeed114992267_HEAD_PLACEHOLDER',
            '07_removable_camera_bracket','13_moving_flex_clamp_base','14_moving_flex_clamp_cap',
            '17_camera_tail_exit_PLACEHOLDER','18_camera_tail_exit_CLEARANCE'}.issubset(moving),moving
    rows=[]
    for oc in m.physical():
        if oc.component.name.startswith('Editable_Legends'):continue
        for b in oc.component.bRepBodies:
            body=tmp.copy(b.createForAssemblyContext(oc))
            rows.append({'path':oc.fullPathName,'name':oc.component.name,'body':body,'bounds':m.bbox(body),
                         'moving':oc.component.name in moving,
                         'dynamic_flex':oc.component.name.startswith(('15_dynamic','16_dynamic'))})
    assert all(r['name']!='Front_Shell' or not r['moving'] for r in rows)
    # The previously sampled flex corridor is a conservative box for each of
    #49 poses. Do not claim continuous flexible-body or magnetic validation.
    motion=json.loads((ROOT/'hardware/mechanical/fusion360/Phase27Prototype/reports/repaired-motion.json').read_text())
    assert len(motion['positions'])==49 and motion['document_version']==11
    delta=json.loads((ROOT/'hardware/mechanical/fusion360/Phase27Prototype/reports/camera-motion-provenance.json').read_text())
    previous=json.loads(Path(r'D:/popcalc-offload/phase27-guide-pin-relief/exports.json').read_text())
    assert delta['version']==12 and delta['timeline']==1706 and delta['reused_actual_v11_poses']==49
    assert delta['source_native_sha256']==previous['native_sha256']
    assert hashlib.sha256(Path(previous['native']).read_bytes()).hexdigest()==previous['native_sha256']
    assert delta['reused_sweep_source_sha256']==motion['source_native_sha256']
    assert hashlib.sha256(Path(r'D:/popcalc-offload/phase27-guide-pin-relief/previous-popcalc_phase27_review.f3d').read_bytes()).hexdigest()==motion['source_native_sha256']
    assert {p.name:p.expression for p in d.userParameters}==previous['parameter_expressions']
    params={p.name:p.expression for p in d.userParameters}
    protected={str(ROOT/manifest[k]):hashlib.sha256((ROOT/manifest[k]).read_bytes()).hexdigest() for k in ['native','canonical_native']}
    protected[str(ROOT/'hardware/popcalc.kicad_pcb')]=hashlib.sha256((ROOT/'hardware/popcalc.kicad_pcb').read_bytes()).hexdigest()
    results=[]
    for label,bounds in TRIALS:
        centre=[(bounds[i]+bounds[i+3])/20 for i in range(3)]
        box=tmp.createBox(adsk.core.OrientedBoundingBox3D.create(adsk.core.Point3D.create(*centre),
            adsk.core.Vector3D.create(1,0,0),adsk.core.Vector3D.create(0,1,0),
            *[(bounds[i+3]-bounds[i])/10 for i in range(3)]))
        static_hits=[];motion_hits=[];minimum=float('inf');nearest=None;exact_tests=0
        for row in rows:
            if row['moving'] or row['dynamic_flex']:continue
            bound=gap(bounds,row['bounds'])
            if bound==0:
                intersection=tmp.copy(box)
                assert tmp.booleanOperation(intersection,row['body'],adsk.fusion.BooleanTypes.IntersectionBooleanType)
                if intersection.faces.count and intersection.volume>1e-10:
                    static_hits.append({'path':row['path'],'overlap_mm3':intersection.volume*1000})
            if bound<=minimum:
                value=m.app.measureManager.measureMinimumDistance(box,row['body']).value*10
                if value<minimum:minimum=value;nearest=row['path']
        for pose in range(49):
            lift=pose*.25
            for row in rows:
                if not row['moving']:continue
                shifted=list(row['bounds']);shifted[1]-=lift;shifted[4]-=lift
                lower=gap(bounds,shifted)
                if lower>minimum:continue
                body=tmp.copy(row['body']);mat=adsk.core.Matrix3D.create()
                mat.translation=adsk.core.Vector3D.create(0,-lift/10,0);assert tmp.transform(body,mat)
                exact_tests+=1
                if lower==0:
                    intersection=tmp.copy(box)
                    assert tmp.booleanOperation(intersection,body,adsk.fusion.BooleanTypes.IntersectionBooleanType)
                    if intersection.faces.count and intersection.volume>1e-10:
                        motion_hits.append({'lift_mm':lift,'path':row['path'],'overlap_mm3':intersection.volume*1000})
                value=m.app.measureManager.measureMinimumDistance(box,body).value*10
                if value<minimum:minimum=value;nearest=row['path']
        flex_gaps=[gap(bounds,b) for pose in motion['positions'] for name,b in pose['dynamic_flex_bounds_mm'].items()]
        results.append({'trial':label,'bounds_mm':bounds,'static_hits':static_hits,'rigid_pose_hits':motion_hits,
            'minimum_probed_rigid_clearance_mm':minimum,'nearest_part':nearest,'exact_moving_body_tests':exact_tests,
            'flex_sampled_box_clearance_lower_bound_mm':min(flex_gaps),
            'source':'TI DBZ max3.04x2.64x1.12mm; long-axis mold allowance0.25mm each end; assumed0.15mm installation height. PCB trial starts at substrate6.555, not a verified B.Cu mounting plane.',
            'selected_position':False})
    assert not doc.isModified and params=={p.name:p.expression for p in d.userParameters}
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in protected.items())
    report={'result':'NATIVE PACKAGING TRIALS EXECUTED; NO SENSOR OR POSITION SELECTED',
        'source':{'lineage':doc.dataFile.id,'version':12,'parameters':217,'timeline':1706,'protected_sha256':protected},
        'moving_rigid_names':sorted(moving),'body_scope':len(rows),'results':results,
        'physical_tested':False,'production_modified':False,'magnetic_field_validated':False,
        'limits':['49 rigid translated poses, not a continuous collision sweep',
                  'Reused v11 flex sample boxes under existing v12 camera-delta provenance; not new flex poses',
                  'Bounding packaging boxes are not exact package models, board lands or harness/connector geometry',
                  'Bracket trials require an unapproved mounting/wiring solution; not parts placed on the main PCB',
                  'No magnet, adhesive, field/stray-motor influence, trip position or startup/power safety qualification']}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'space-audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['results','source']}))
    print(json.dumps([{'trial':r['trial'],'static_hits':len(r['static_hits']),'motion_hits':len(r['rigid_pose_hits']),
                       'minimum_rigid_mm':r['minimum_probed_rigid_clearance_mm']} for r in results]))
