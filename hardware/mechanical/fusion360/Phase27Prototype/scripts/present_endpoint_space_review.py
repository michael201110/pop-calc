"""Native inspection image of trials; never modifies the product or review archive."""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-endpoint-space')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    app=adsk.core.Application.get();original=app.activeDocument
    assert original.dataFile.versionNumber==12 and not original.isModified
    report=json.loads((OUT/'review.json').read_text());audit=json.loads((OUT/'space-audit.json').read_text())
    assert hashlib.sha256(Path(report['native']).read_bytes()).hexdigest()==report['native_sha256']
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(report['native']))
    assert doc
    doc.activate()
    m=Power()
    assert m.d.userParameters.count==15 and app.activeDocument==doc
    for oc in m.root.occurrences:
        oc.isLightBulbOn=True
        for body in oc.component.bRepBodies:body.isLightBulbOn=True
        if any(name in oc.component.name for name in ['Front_Shell','Rear_Shell','popcalc_PCB']):
            oc.isLightBulbOn=False
        if oc.component.name.endswith('_NOT_SELECTED'):
            trial=next(r for r in audit['results'] if oc.component.name==r['trial']+'_NOT_SELECTED')
            color=(210,55,45) if trial['static_hits'] or trial['rigid_pose_hits'] else (235,160,35)
            body=oc.component.bRepBodies.item(0)
            appearance=m.d.appearances.addByCopy(body.appearance,'REVIEW_'+trial['trial'])
            changed=False
            for prop in appearance.appearanceProperties:
                if prop.id in ['opaque_albedo','surface_albedo','metal_f0']:
                    cp=adsk.core.ColorProperty.cast(prop)
                    if cp:cp.value=adsk.core.Color.create(*color,255);changed=True
            assert changed
            body.appearance=appearance
    vp=app.activeViewport;camera=adsk.core.Camera.create()
    camera.cameraType=adsk.core.CameraTypes.OrthographicCameraType
    camera.eye=adsk.core.Point3D.create(12,6,6);camera.target=adsk.core.Point3D.create(7.3,2.5,.95)
    camera.upVector=adsk.core.Vector3D.create(0,0,1);camera.isFitView=False;camera.viewExtents=6
    vp.camera=camera;adsk.doEvents();assert vp.refresh()
    # Let Fusion return to its normal graphics loop before capturing. A nonempty
    # PNG created and closed within this script was entirely background pixels.
    # Inspect before accepting any capture. The separate graphics-loop attempt
    # also remained blank; neither PNG is accepted evidence. Close only this
    # owned derived review and restore the saved original after inspection.
    image=OUT/'native-endpoint-trials-exposed.png'
    assert not original.isModified and original.dataFile.versionNumber==12
    (OUT/'view.json').write_text(json.dumps({'image':str(image),'review_native_sha256':report['native_sha256'],
        'legend':'RED: conservative envelope trial intersects. AMBER: no sampled rigid-envelope hit; NOT approved fit.',
        'hidden_for_inspection':['front','rear','PCB'],'product_modified':False,
        'review_archive_modified':False,'physical_tested':False,
        'capture_status':'PENDING separate graphics-loop capture; old PNG is blank'},indent=2),encoding='utf8')
    print('Derived review left open for graphics-loop capture; original product remains saved')
