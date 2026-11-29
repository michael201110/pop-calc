"""Reopen native specimen history and every STEP in Fusion; test local fits."""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-v12-keeper-specimens')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
sys.path.insert(0,str(Path(__file__).parent) if '__file__' in globals() else str(ROOT/'hardware/mechanical/fusion360/Phase27Prototype/scripts'))
from p26c_common import Power
from build_keeper_slot_specimens import same_shape


def run(_context: str):
    app=adsk.core.Application.get(); original=app.activeDocument
    assert original.dataFile.versionNumber==12 and not original.isModified
    report=json.loads((OUT/'construction.json').read_text())
    assert original.dataFile.id==report['source']['lineage']
    digest=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert digest(report['native'])==report['native_sha256']
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(report['native']))
    assert doc
    m=Power(); tmp=adsk.fusion.TemporaryBRepManager.get()
    assert m.d.userParameters.count==report['parameters'] and m.d.timeline.count==report['timeline']
    assert m.d.computeAll() and not m.errors(),m.errors()
    occurrences=list(m.root.occurrences)
    assert len(occurrences)==4
    bodies={o.component.name:tmp.copy(o.component.bRepBodies.item(0)) for o in occurrences}
    blade=bodies['KEEPER_V12_EXACT_GEOMETRY']
    fits=[]
    for index,gap in enumerate([.02,.1,.2]):
        channel=bodies[f'CHANNEL_{index+1}_GAP_{gap:.2f}mm_PER_SIDE']
        clearance=app.measureManager.measureMinimumDistance(channel,blade).value*10
        assert abs(clearance-min(gap,.1))<1e-6,(gap,clearance)
        # Nearest distance also sees the unchanged0.10mm side fit. Inspect
        # horizontal slot faces explicitly for the actual vertical dimension.
        blade_low=blade.boundingBox.minPoint.z*10
        blade_high=blade.boundingBox.maxPoint.z*10
        horizontal=[]
        for face in channel.faces:
            box=face.boundingBox
            if abs(box.maxPoint.z-box.minPoint.z)<1e-8:
                horizontal.append(box.minPoint.z*10)
        assert any(abs(z-(blade_low-gap))<1e-6 for z in horizontal)
        assert any(abs(z-(blade_high+gap))<1e-6 for z in horizontal)
        for step in range(17):
            tool=tmp.copy(blade); mt=adsk.core.Matrix3D.create()
            mt.translation=adsk.core.Vector3D.create(step*.25/10,0,0)
            assert tmp.transform(tool,mt)
            intersection=tmp.copy(channel)
            assert tmp.booleanOperation(intersection,tool,adsk.fusion.BooleanTypes.IntersectionBooleanType)
            assert intersection.faces.count==0,(index,step,intersection.volume*1000)
        # Fault injection: lifting the installed blade beyond the proposed
        # running gap must hit the roof. This catches an absent/oversized slot.
        tool=tmp.copy(blade); mt=adsk.core.Matrix3D.create()
        mt.translation=adsk.core.Vector3D.create(0,0,(gap+.05)/10)
        assert tmp.transform(tool,mt)
        intersection=tmp.copy(channel)
        assert tmp.booleanOperation(intersection,tool,adsk.fusion.BooleanTypes.IntersectionBooleanType)
        assert intersection.faces.count>0 and intersection.volume>1e-8
        fits.append({'gap_per_side_mm':gap,'measured_minimum_mm':clearance,
                     'vertical_floor_gap_mm':gap,'vertical_roof_gap_mm':gap,
                     'vertical_gaps_verified_against_native_faces':True,
                     'inward_release_poses_clear':17,'roof_collision_fault_rejected':True})
    p=m.d.userParameters.itemByName('fit_gap'); p.expression='.04 mm'
    assert m.d.computeAll() and not m.errors()
    first=occurrences[0].component.bRepBodies.item(0)
    assert abs(app.measureManager.measureMinimumDistance(tmp.copy(first),blade).value*10-.04)<1e-6
    p.expression='.02 mm'; assert m.d.computeAll() and not m.errors()
    for o in occurrences:
        same_shape(tmp,bodies[o.component.name],o.component.bRepBodies.item(0))
    vp=app.activeViewport; camera=vp.camera
    camera.isPerspective=False; camera.eye=adsk.core.Point3D.create(4,-6,7)
    camera.target=adsk.core.Point3D.create(2,.4,.2)
    camera.upVector=adsk.core.Vector3D.create(0,0,1); camera.isFitView=True
    vp.camera=camera; adsk.doEvents(); assert vp.refresh()
    assert vp.saveAsImageFile(str(OUT/'native-process-specimens.png'),1400,900)
    original.activate(); doc.close(False)
    reopened=[]
    for item in report['parts']:
        assert digest(item['step'])==item['step_sha256']
        assert digest(item['stl'])==item['stl_sha256']
        imported=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(item['step']))
        assert imported
        d=adsk.fusion.Design.cast(app.activeProduct)
        bb=list(d.rootComponent.bRepBodies)+[b.createForAssemblyContext(o) for o in d.rootComponent.allOccurrences for b in o.component.bRepBodies]
        assert len(bb)==1
        same_shape(tmp,bodies[item['component']],bb[0])
        reopened.append({'step':item['step'],'exact_bidirectional_difference_empty':True})
        original.activate(); imported.close(False)
    assert not original.isModified and original.dataFile.versionNumber==12
    assert {p.name:p.expression for p in adsk.fusion.Design.cast(original.products.itemByProductType('DesignProductType')).userParameters}==report['source']['source_parameters']
    result={'result':'NATIVE HISTORY, DRIVING PARAMETER, LOCAL FITS AND ALL STEP REOPENS PASS',
            'source_version':12,'native_sha256':report['native_sha256'],
            'parts':reopened,'local_fits':fits,'clear_release_poses':51,
            'deliberate_roof_collisions_detected':3,'physical_tested':False,
            'product_modified':False,'limits':report['limits']}
    (OUT/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result))
