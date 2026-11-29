"""Native derived packaging review with source camera context and trial boxes.

Not a product edit, sensor bracket design, PCB placement or selected component.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-endpoint-space')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase27Prototype/scripts'))
from p26c_common import Power
from build_keeper_slot_specimens import same_shape


def run(_context: str):
    source=Power();app=source.app;original=app.activeDocument
    audit=json.loads((OUT/'space-audit.json').read_text())
    assert original.dataFile.id==audit['source']['lineage'] and original.dataFile.versionNumber==12 and not original.isModified
    assert source.d.userParameters.count==217 and source.d.timeline.count==1706
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in audit['source']['protected_sha256'].items())
    native=OUT/'endpoint-packaging-REVIEW-NOT-SELECTED.f3d';assert not native.exists()
    tmp=adsk.fusion.TemporaryBRepManager.get()
    # Keep clipping planes outside the real top and front/rear surfaces. A
    # coincident cut at Y0/Z14 was investigated after a thin STEP discrepancy.
    # Moving the inspection crop did NOT remove that discrepancy; preserve the
    # exact-comparison failure rather than approving it by volume tolerance.
    crop=tmp.createBox(adsk.core.OrientedBoundingBox3D.create(adsk.core.Point3D.create(7.3,2.55,.7),
        adsk.core.Vector3D.create(1,0,0),adsk.core.Vector3D.create(0,1,0),4.6,5.3,1.6))
    context=[]
    for oc in source.physical():
        if not ('Pop_Up_Camera' in oc.fullPathName or oc.component.name in ['Front_Shell','Rear_Shell','popcalc_PCB'] or oc.component.name.startswith('F1_')):continue
        for b in oc.component.bRepBodies:
            body=tmp.copy(b.createForAssemblyContext(oc))
            assert tmp.booleanOperation(body,crop,adsk.fusion.BooleanTypes.IntersectionBooleanType)
            if body.faces.count:
                context.append((oc.component.name,body,b.appearance))
    assert len(context)>20
    doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType);m=Power()
    m.param('trial_width','2.64 mm','DBZ total lead span maximum; not selected package placement')
    m.param('trial_length','3.54 mm','3.04mm body max plus0.25mm mold allowance at each end')
    m.param('trial_installed_height','1.27 mm','1.12mm package max plus ASSUMED0.15mm installation allowance')
    snapshots=[]
    for i,(name,body,appearance) in enumerate(context):
        oc=m.root.occurrences.addNewComponent(adsk.core.Matrix3D.create());oc.component.name=f'CONTEXT_{i+1}_{name}'
        bf=oc.component.features.baseFeatures.add();bf.name='Exact cropped saved-v12 context snapshot'
        assert bf.startEdit();assert oc.component.bRepBodies.add(body,bf);assert bf.finishEdit()
        b=oc.component.bRepBodies.item(0);same_shape(tmp,body,b)
        if appearance:b.appearance=m.d.appearances.addByCopy(appearance,'CONTEXT_'+str(i))
        if name in ['Front_Shell','Rear_Shell']:b.opacity=.2
        snapshots.append((oc,body))
    trials=[]
    for i,row in enumerate(audit['results']):
        number=i+1;bb=row['bounds_mm'];prefix=f'trial{number}'
        for axis,value in zip('xyz',bb[:3]):m.param(prefix+'_'+axis,f'{value} mm','Unapproved space trial, no PCB or product placement')
        oc=m.root.occurrences.addNewComponent(adsk.core.Matrix3D.create());oc.component.name=row['trial']+'_NOT_SELECTED'
        m.box(oc.component,prefix+'_x',prefix+'_y',prefix+'_z','trial_width','trial_length','trial_installed_height',name='Parametric conservative package reserve only')
        oc.attributes.add('Phase27','role','Package-space trial, not an adopted sensor/mount')
        trials.append(oc)
    assert m.d.computeAll() and not m.errors(),m.errors()
    assert m.d.userParameters.count==15
    saved=[tmp.copy(o.component.bRepBodies.item(0)) for o in trials]
    m.d.userParameters.itemByName('trial_width').expression='2.74 mm'
    assert m.d.computeAll() and not m.errors()
    for oc,row in zip(trials,audit['results']):assert abs(m.bbox(oc)[3]-row['bounds_mm'][0]-2.74)<1e-6
    m.d.userParameters.itemByName('trial_width').expression='2.64 mm'
    assert m.d.computeAll() and not m.errors()
    for oc,old in zip(trials,saved):same_shape(tmp,old,oc.component.bRepBodies.item(0))
    for oc,old in snapshots:same_shape(tmp,old,oc.component.bRepBodies.item(0))
    assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(native)))
    step=OUT/'endpoint-packaging-REVIEW-NOT-FOR-MANUFACTURE.step'
    assert m.d.exportManager.execute(m.d.exportManager.createSTEPExportOptions(str(step)))
    part_records=[{'name':oc.component.name,'bounds_mm':m.bbox(oc.component.bRepBodies.item(0)),
                   'volume_mm3':oc.component.bRepBodies.item(0).volume*1000} for oc,_ in snapshots]
    part_records += [{'name':oc.component.name,'bounds_mm':m.bbox(oc),'volume_mm3':oc.component.bRepBodies.item(0).volume*1000} for oc in trials]
    vp=app.activeViewport;cam=vp.camera;cam.isPerspective=False
    cam.eye=adsk.core.Point3D.create(12,6,6);cam.target=adsk.core.Point3D.create(7.25,2.5,.9)
    cam.upVector=adsk.core.Vector3D.create(0,0,1);cam.isFitView=True;vp.camera=cam;adsk.doEvents();assert vp.refresh()
    assert vp.saveAsImageFile(str(OUT/'native-packing-review.png'),1400,1000)
    result={'result':'NATIVE DERIVED PACKING REVIEW BUILT; REOPEN PENDING','native':str(native),
        'native_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),'step':str(step),
        'step_sha256':hashlib.sha256(step.read_bytes()).hexdigest(),
        'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,'parts':part_records,
        'source_audit_sha256':hashlib.sha256((OUT/'space-audit.json').read_bytes()).hexdigest(),
        'context_bodies':len(snapshots),'trial_boxes':4,'product_modified':False,'physical_tested':False,
        'limits':['Exact cropped source body snapshots; only trial box dimensions/locations have driving parameters',
                  'No bracket, magnet, sensor footprint, PCB move, wiring or magnetic detection design is implemented',
                  'Context omits other calculator regions; use full audit for declared103-body scope',
                  'All trials are unapproved spatial experiments; not a native sensor component or manufacture output']}
    (OUT/'review.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    original.activate();doc.close(False)
    assert not original.isModified and original.dataFile.versionNumber==12
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in audit['source']['protected_sha256'].items())
    print(json.dumps({k:v for k,v in result.items() if k!='parts'}))
