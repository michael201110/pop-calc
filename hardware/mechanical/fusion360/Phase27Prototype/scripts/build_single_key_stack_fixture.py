"""Exact SW10 key/front/guide crops, with native editable motion parameters.

Local test pieces only: no new electronics, fixture PCB or product change.
Copied geometry is explicitly a native base-feature snapshot, not regenerated
key feature history. Existing calculator retains the fully parametric source.
"""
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
from p26c_common import Power, V
from build_keeper_slot_specimens import same_shape


def run(_context: str):
    source=Power(); app=source.app; original=app.activeDocument
    report=json.loads((OUT/'native-stack.json').read_text())
    assert original.dataFile.id==report['source']['lineage'] and original.dataFile.versionNumber==12
    assert not original.isModified and source.d.userParameters.count==217 and source.d.timeline.count==1706
    native=OUT/'single-key-source-stack.f3d'; assert not native.exists()
    key_record=next(k for k in report['keys'] if k['reference']=='SW10')
    parent=next(o for o in source.root.allOccurrences if o.fullPathName==key_record['path'])
    key=next(o for o in source.root.allOccurrences if o.fullPathName.startswith(parent.fullPathName+'+') and o.component.name.startswith('KEYCAP_'))
    centre=[(key_record['bounds_mm'][i]+key_record['bounds_mm'][i+3])/2 for i in range(2)]
    tmp=adsk.fusion.TemporaryBRepManager.get()
    shift=adsk.core.Matrix3D.create(); shift.translation=adsk.core.Vector3D.create(-centre[0]/10,-centre[1]/10,0)
    crop=tmp.createBox(adsk.core.OrientedBoundingBox3D.create(adsk.core.Point3D.create(0,0,.7),
        adsk.core.Vector3D.create(1,0,0),adsk.core.Vector3D.create(0,1,0),1.2,1.1,1.6))
    selected=[]
    for label,oc,moving in [('FRONT_SW10_CROP',source.findp('Front_Shell'),None),
                             ('GUIDE_SW10_CROP',source.findp('P26_KEYED_GUIDE'),'guide_lift'),
                             ('KEY_SW10_SOURCE',key,'key_press')]:
        assert oc.component.bRepBodies.count==1
        body=tmp.copy(oc.component.bRepBodies.item(0).createForAssemblyContext(oc))
        assert tmp.transform(body,shift)
        if label!='KEY_SW10_SOURCE':
            assert tmp.booleanOperation(body,crop,adsk.fusion.BooleanTypes.IntersectionBooleanType)
        assert body.isSolid and body.faces.count
        selected.append((label,body,moving,oc.component.bRepBodies.item(0).appearance))
    doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); m=Power()
    m.param('key_press','0 mm','Positive into calculator; set only within study bounds')
    m.param('guide_lift','0 mm','0 to0.04mm existing rigid float envelope; no strength allowance')
    records={}
    for label,body,moving,appearance in selected:
        oc=m.root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); c=oc.component; c.name=label
        bf=c.features.baseFeatures.add(); bf.name='Exact saved v12 source BRep snapshot'
        assert bf.startEdit(); added=c.bRepBodies.add(body,bf); assert added
        assert bf.finishEdit()
        b=c.bRepBodies.item(0)
        if appearance:b.appearance=m.d.appearances.addByCopy(appearance,'SOURCE_'+label)
        same_shape(tmp,body,b)
        if moving:
            col=adsk.core.ObjectCollection.create(); col.add(b)
            inp=c.features.moveFeatures.createInput2(col)
            assert inp.defineAsTranslateXYZ(V('0 mm'),V('0 mm'),V(moving),True)
            c.features.moveFeatures.add(inp).name='Study position driven by '+moving
        records[label]=oc
    assert m.d.computeAll() and not m.errors(),m.errors()
    samples=[]
    for lift,press,blocked in [(0,.199,False),(0,.201,True),(.04,.239,False),(.04,.241,True)]:
        m.d.userParameters.itemByName('guide_lift').expression=f'{lift} mm'
        m.d.userParameters.itemByName('key_press').expression=f'{press} mm'
        assert m.d.computeAll() and not m.errors(),m.errors()
        hits=m.hits([records['KEY_SW10_SOURCE'],records['GUIDE_SW10_CROP']])
        assert bool(hits)==blocked,(lift,press,hits)
        samples.append({'guide_lift_mm':lift,'key_press_mm':press,'guide_collision':bool(hits)})
    for name in ['key_press','guide_lift']:m.d.userParameters.itemByName(name).expression='0 mm'
    assert m.d.computeAll() and not m.errors()
    exports=[]
    for label,body,moving,appearance in selected:
        c=records[label].component; same_shape(tmp,body,c.bRepBodies.item(0))
        stem=label.lower(); step=OUT/(stem+'.step'); stl=OUT/(stem+'.stl')
        assert m.d.exportManager.execute(m.d.exportManager.createSTEPExportOptions(str(step),c))
        opt=m.d.exportManager.createSTLExportOptions(c,str(stl)); opt.isBinaryFormat=True
        opt.unitType=adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        opt.meshRefinement=adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        assert m.d.exportManager.execute(opt)
        exports.append({'component':label,'step':str(step),'stl':str(stl),
                        'step_sha256':hashlib.sha256(step.read_bytes()).hexdigest(),
                        'stl_sha256':hashlib.sha256(stl.read_bytes()).hexdigest(),
                        'component_bounds_mm':m.bbox(c.bRepBodies.item(0))})
    assert m.d.exportManager.execute(m.d.exportManager.createFusionArchiveExportOptions(str(native)))
    result={'result':'SOURCE-MATCHED SINGLE-KEY NATIVE BUILT; REOPEN PENDING','native':str(native),
            'native_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),'parts':exports,
            'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,'source':report['source'],
            'source_switch':'SW10','source_centre_mm':centre,'source_shapes_exact':True,
            'motion_samples':samples,'product_modified':False,'physical_tested':False,
            'limits':['Exact base-feature shape snapshots with parametric position studies, not regenerated product key history',
                      'Local12x11mm front/guide crops omit global stiffness and positive retention',
                      'No switch/PCB is supplied by this fixture; electrical datum must be independently mounted/measured',
                      'Not a self-supporting test rig; secure pieces with measured external tooling before testing',
                      'Do not load a real switch without supplier force/stroke limits and measured hard stop']}
    (OUT/'fixture.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    original.activate(); doc.close(False)
    assert not original.isModified and original.dataFile.versionNumber==12
    print(json.dumps({k:v for k,v in result.items() if k not in ['parts','limits']}))
