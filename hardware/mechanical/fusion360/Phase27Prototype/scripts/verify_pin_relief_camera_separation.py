"""Prove the keeper delta cannot add a camera collision at the verified poses.

Reuse the 49 actual v11 motion checks only after native solid differences prove
where new material exists. Bound its distance from the old containing boxes.
This is explicitly a delta proof, not a freshly executed v12 49-pose sweep.
"""
import hashlib
import json
import math
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-relief')
CAD=ROOT/'hardware/mechanical/fusion360/Phase27Prototype'
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();app=m.app;product=app.activeDocument
    ex=json.loads((OUT/'exports.json').read_text())
    previous=json.loads((OUT/'before-current-exports.json').read_text())
    construction=json.loads((OUT/'construction.json').read_text())
    motion=json.loads(Path(r'D:/popcalc-offload/phase27-v11-motion/repaired-motion.json').read_text())
    audit_path=OUT/'v11-final-native-audit.json'
    if not audit_path.exists():audit_path=CAD/'reports/final-native-audit.json'
    old_audit=json.loads(audit_path.read_text())
    assert product.dataFile.name=='pop!calc' and not product.isModified and product.dataFile.versionNumber==12
    assert product.dataFile.id==ex['lineage']
    assert app.documents.count==1
    assert m.d.userParameters.count==ex['parameters'] and m.d.timeline.count==ex['timeline']
    assert previous['version']==old_audit['version']==motion['document_version']==11
    assert len(motion['positions'])==49 and motion['guide_keepers_included']==6
    assert all(not p['positive_volume_interferences'] for p in motion['positions'])
    assert hashlib.sha256((OUT/'previous-popcalc_phase27_review.f3d').read_bytes()).hexdigest()==motion['source_native_sha256']
    assert construction['unchanged_exact_solid_count']==90
    assert all('Pop_Up_Camera' not in r['path'] for r in construction['changed'])
    old_front=next(p for p in previous['parts'] if p['part']=='Front_Shell')
    step=OUT/'v11-parts'/Path(old_front['step']).name
    if not step.exists():step=ROOT/old_front['step']
    assert hashlib.sha256(step.read_bytes()).hexdigest()==old_front['step_sha256']
    tmp=adsk.fusion.TemporaryBRepManager.get()
    front=m.findp('Front_Shell')
    assert max(abs(a-b) for a,b in zip(front.transform2.asArray(),adsk.core.Matrix3D.create().asArray()))<1e-8
    actual=tmp.copy(front.component.bRepBodies.item(0).createForAssemblyContext(front))
    doc=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(step)))
    d=adsk.fusion.Design.cast(app.activeProduct)
    bodies=list(d.rootComponent.bRepBodies)+[b.createForAssemblyContext(o) for o in d.rootComponent.allOccurrences for b in o.component.bRepBodies]
    assert len(bodies)==1
    old=tmp.copy(bodies[0])
    product.activate();doc.close(False)
    added=tmp.copy(actual)
    assert tmp.booleanOperation(added,old,adsk.fusion.BooleanTypes.DifferenceBooleanType)
    assert added.faces.count>0
    remainder=tmp.copy(added);regions=[];maximum_extension=0
    for keeper in [o for o in m.physical() if o.component.name.startswith('P27_')]:
        y=float(keeper.attributes.itemByName('Phase27','guide_keeper_y').value)
        right=keeper.attributes.itemByName('Phase27','guide_keeper_side').value=='RIGHT'
        x1,x2=(88,93.8) if right else (1.2,7)
        z1=m.n('front_face_z+front_skin');z2=m.n('guide_keeper_roof_top')
        sy=m.n('guide_keeper_support_y')
        bounds=[x1,y-sy/2,z1,x2,y+sy/2,z2]
        box=tmp.createBox(adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create((x1+x2)/20,y/10,(z1+z2)/20),
            adsk.core.Vector3D.create(1,0,0),adsk.core.Vector3D.create(0,1,0),
            (x2-x1)/10,sy/10,(z2-z1)/10))
        assert tmp.booleanOperation(remainder,box,adsk.fusion.BooleanTypes.DifferenceBooleanType)
        blade=tmp.copy(keeper.component.bRepBodies.item(0).createForAssemblyContext(keeper))
        assert tmp.booleanOperation(blade,box,adsk.fusion.BooleanTypes.DifferenceBooleanType)
        assert blade.faces.count==0,keeper.fullPathName
        prior=next(r['bbox_mm'] for r in old_audit['physical_items'] if r['path']==keeper.fullPathName)
        extension=math.sqrt(sum(max(0,prior[i]-bounds[i],bounds[i+3]-prior[i+3])**2 for i in range(3)))
        maximum_extension=max(maximum_extension,extension)
        regions.append({'keeper':keeper.fullPathName,'new_material_containing_box_mm':bounds,
                        'old_keeper_containing_box_mm':prior,'maximum_extension_from_old_box_mm':extension})
    assert remainder.faces.count==0,'New front material exists outside the six verified containing boxes'
    lower_bound=motion['minimum_keeper_camera_box_clearance_lower_bound_mm']-maximum_extension
    assert lower_bound>21,lower_bound
    report={'result':'NATIVE DELTA SEPARATION PROOF PASS; NOT A NEW FULL MOTION SWEEP',
            'version':12,'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,
            'source_native_sha256':ex['native_sha256'],'reused_sweep_source_sha256':motion['source_native_sha256'],
            'v11_front_STEP':str(step),'v11_audit':str(audit_path),
            'reused_actual_v11_poses':49,'fresh_v12_full_sweep_poses':0,
            'unchanged_exact_native_solids':90,'all_added_front_and_keeper_material_contained':True,
            'containing_regions':regions,'maximum_containing_box_extension_mm':maximum_extension,
            'conservative_added_material_camera_clearance_lower_bound_mm':lower_bound,
            'source_modified':product.isModified,'physical_tested':False,
            'limitations':['Discrete sampled v11 poses plus spatially disjoint v12 material delta',
                          'Existing unchanged camera feature definitions and original208 parameter expressions retained',
                          'No continuous swept-solid, dynamic flex fatigue, strength or manufacturing qualification']}
    assert not product.isModified
    (OUT/'camera-delta.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='containing_regions'}))
