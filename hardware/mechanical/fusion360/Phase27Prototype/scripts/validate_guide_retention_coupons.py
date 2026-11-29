"""Actually reopen the small native and six STEP specimens in Fusion.

Correctly distinguishes exploded assembly coordinates from per-component exports.
Never modifies the calculator. Outputs are geometric evidence, not thread tests.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT = Path(r'D:/popcalc-offload/phase27-guide-retention')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def bounds(bodies):
    boxes = [b.boundingBox for b in bodies]
    return [min(getattr(b.minPoint,k) for b in boxes)*10 for k in 'xyz'] + [
        max(getattr(b.maxPoint,k) for b in boxes)*10 for k in 'xyz']


def run(_context: str):
    app=adsk.core.Application.get()
    original=app.activeDocument
    assert original.dataFile.name=='pop!calc' and not original.isModified
    report=json.loads((OUT/'report.json').read_text(encoding='utf8'))
    assert hashlib.sha256(Path(report['native']).read_bytes()).hexdigest()==report['native_sha256']
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(report['native']))
    assert doc
    m=Power()
    assert m.d.userParameters.count==report['parameters']==19
    assert m.d.timeline.count==report['timeline'] and m.d.timeline.count>=78
    assert m.d.computeAll() and not m.errors(),m.errors()
    corrected=[]
    for item in report['parts']:
        oc=next(o for o in m.root.occurrences if o.component.name==item['component'])
        bb=bounds(oc.component.bRepBodies)
        corrected.append({**item,'component_bounds_mm':bb,'assembly_bounds_mm':m.bbox(oc)})
        assert oc.component.bRepBodies.count==1
        body=oc.component.bRepBodies.item(0)
        index=int(item['component'].split('_')[1])-1
        expected_y=0 if item['component'].startswith('BASE') else 16
        assert abs(m.bbox(oc)[0]-index*18)<1e-6
        assert abs(m.bbox(oc)[1]-expected_y)<1e-6
        if item['component'].startswith('BASE'):
            # Actual blind hole preserves the complete1mm skin underneath it.
            assert body.pointContainment(adsk.core.Point3D.create(.6,.6,.155))==adsk.fusion.PointContainment.PointInsidePointContainment
            assert body.pointContainment(adsk.core.Point3D.create(.6,.6,.17))==adsk.fusion.PointContainment.PointOutsidePointContainment
            assert abs(bb[2]-.6)<1e-6 and abs(bb[5]-2.3)<1e-6
        else:
            assert abs(bb[2]-2.3)<1e-6 and abs(bb[5]-3.8)<1e-6
    # Recompute a real driving parameter edit in the reopened native, restore it.
    p=m.d.userParameters.itemByName('collar_extra')
    p.expression='.8 mm'
    assert m.d.computeAll() and not m.errors()
    for oc in m.root.occurrences:
        if oc.component.name.startswith('GUIDE'):
            assert abs(bounds(oc.component.bRepBodies)[5]-3.9)<1e-6
    p.expression='.7 mm'
    assert m.d.computeAll() and not m.errors()
    for oc in m.root.occurrences:
        index=int(oc.component.name.split('_')[1])-1
        expected_y=0 if oc.component.name.startswith('BASE') else 16
        assert abs(m.bbox(oc)[0]-index*18)<1e-6
        assert abs(m.bbox(oc)[1]-expected_y)<1e-6
    vp=app.activeViewport
    ca=vp.camera
    ca.isPerspective=False
    ca.eye=adsk.core.Point3D.create(2.4,1.4,11)
    ca.target=adsk.core.Point3D.create(2.4,1.4,.2)
    ca.upVector=adsk.core.Vector3D.create(0,1,0)
    # Fixed view size avoids cropping when the saved image aspect ratio differs
    # from the user's very wide live Fusion viewport.
    ca.isFitView=False
    ca.viewExtents=7
    vp.camera=ca
    adsk.doEvents()
    assert vp.refresh()
    assert vp.saveAsImageFile(str(OUT/'native-specimens.png'),1400,1000)
    original.activate(); doc.close(False)
    reopened=[]
    for item in corrected:
        path=Path(item['step'])
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['step_sha256']
        doc=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(path)))
        assert doc
        d=adsk.fusion.Design.cast(app.activeProduct)
        bodies=list(d.rootComponent.bRepBodies)+[b.createForAssemblyContext(o) for o in d.rootComponent.allOccurrences for b in o.component.bRepBodies]
        assert len(bodies)==1
        bb=bounds(bodies)
        delta=max(abs(a-b) for a,b in zip(bb,item['component_bounds_mm']))
        assert delta<.002,(path,bb,item['component_bounds_mm'])
        volume=sum(b.volume for b in bodies)*1000
        assert abs(volume-item['volume_mm3'])<.002
        reopened.append({'step':str(path),'bounds_mm':bb,'volume_mm3':volume,'delta_mm':delta,'reopened_in_Fusion':True})
        original.activate();doc.close(False)
    assert not original.isModified and original.dataFile.versionNumber==report['source']['version']
    # Preserve the initial ambiguously named assembly bbox instead of silently
    # presenting it as a per-component export coordinate.
    if 'bounds_mm' in report['parts'][0]:
        initial=OUT/'report-initial-assembly-bounds.json'
        assert not initial.exists()
        initial.write_text(json.dumps(report,indent=2),encoding='utf8')
    report['parts']=[{k:v for k,v in i.items() if k!='bounds_mm'} for i in corrected]
    report['coordinate_note']='Component exports use local geometry; exploded assembly placements are separately named.'
    (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    result={'native_reopened':True,'native_sha256':report['native_sha256'],
            'parameters':19,'timeline':report['timeline'],'feature_errors_warnings':[],
            'source_calculator_unchanged':True,'blind_pilot_skin_checks':3,
            'restored_parameter_edit':True,'STEP':reopened,
            'report_sha256':hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest(),
            'physical_tested':False,'manufacturing_release':False}
    (OUT/'validation.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='STEP'}))
