"""Actually reopen the local native and all STEP parts; restore motion edits."""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-v12-key-stack')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase27Prototype/scripts'))
from p26c_common import Power
from build_keeper_slot_specimens import same_shape


def run(_context: str):
    app=adsk.core.Application.get(); original=app.activeDocument
    report=json.loads((OUT/'fixture.json').read_text())
    assert original.dataFile.id==report['source']['lineage'] and original.dataFile.versionNumber==12
    assert not original.isModified
    digest=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert digest(report['native'])==report['native_sha256']
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(report['native']))
    assert doc
    m=Power(); tmp=adsk.fusion.TemporaryBRepManager.get()
    assert m.d.userParameters.count==report['parameters']==2
    assert m.d.timeline.count==report['timeline']==8
    assert m.d.computeAll() and not m.errors(),m.errors()
    pieces={o.component.name:o for o in m.root.occurrences}
    assert len(pieces)==3
    baseline={name:tmp.copy(o.component.bRepBodies.item(0)) for name,o in pieces.items()}
    tested=[]
    for row in report['motion_samples']:
        m.d.userParameters.itemByName('key_press').expression=f"{row['key_press_mm']} mm"
        m.d.userParameters.itemByName('guide_lift').expression=f"{row['guide_lift_mm']} mm"
        assert m.d.computeAll() and not m.errors(),m.errors()
        hits=m.hits([pieces['KEY_SW10_SOURCE'],pieces['GUIDE_SW10_CROP']])
        assert bool(hits)==row['guide_collision'],(row,hits)
        tested.append({**row,'reopened_history_recomputed':True})
    for name in ['key_press','guide_lift']:m.d.userParameters.itemByName(name).expression='0 mm'
    assert m.d.computeAll() and not m.errors()
    for name,o in pieces.items():same_shape(tmp,baseline[name],o.component.bRepBodies.item(0))
    pieces['FRONT_SW10_CROP'].component.bRepBodies.item(0).opacity=.3
    pieces['GUIDE_SW10_CROP'].component.bRepBodies.item(0).opacity=.5
    vp=app.activeViewport; camera=vp.camera; camera.isPerspective=False
    camera.eye=adsk.core.Point3D.create(1.6,-2,-1.3); camera.target=adsk.core.Point3D.create(0,0,.22)
    camera.upVector=adsk.core.Vector3D.create(0,0,-1); camera.isFitView=True
    vp.camera=camera; adsk.doEvents(); assert vp.refresh()
    assert vp.saveAsImageFile(str(OUT/'single-key-native-inspection.png'),1200,1000)
    original.activate();doc.close(False)
    reopened=[]
    for item in report['parts']:
        assert digest(item['step'])==item['step_sha256'] and digest(item['stl'])==item['stl_sha256']
        imported=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(item['step']))
        assert imported
        d=adsk.fusion.Design.cast(app.activeProduct)
        bodies=list(d.rootComponent.bRepBodies)+[b.createForAssemblyContext(o) for o in d.rootComponent.allOccurrences for b in o.component.bRepBodies]
        assert len(bodies)==1
        same_shape(tmp,baseline[item['component']],bodies[0])
        reopened.append({'step':item['step'],'exact_bidirectional_difference_empty':True})
        original.activate();imported.close(False)
    assert not original.isModified and original.dataFile.versionNumber==12
    result={'result':'REOPENED NATIVE MOTION, EXACT RESTORE AND THREE STEP COMPARISONS PASS',
            'native_sha256':report['native_sha256'],'parts':reopened,'motion_samples':tested,
            'product_modified':False,'physical_tested':False,'limits':report['limits']}
    (OUT/'fixture-verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result))
