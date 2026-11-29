"""Exact native cutaway views; not an alternative enclosure or product source."""
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-keepers')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();app=m.app;product=app.activeDocument
    exports=json.loads((OUT/'exports.json').read_text(encoding='utf8'))
    assert product.dataFile.name=='pop!calc' and product.dataFile.versionNumber==exports['version'] and not product.isModified
    assert m.d.userParameters.count==exports['parameters'] and m.d.timeline.count==exports['timeline']
    tmp=adsk.fusion.TemporaryBRepManager.get()
    clip=tmp.createBox(adsk.core.OrientedBoundingBox3D.create(
        adsk.core.Point3D.create(.7,7.5,.43),adsk.core.Vector3D.create(1,0,0),
        adsk.core.Vector3D.create(0,1,0),1.4,.8,.74))
    selected=[]
    for prefix,opacity in [('Front_Shell',.45),('Rear_Shell',.7),('popcalc_PCB',.15),
                           ('P26_KEYED_GUIDE',.8),('P27_LEFT_REMOVABLE_GUIDE_KEEPER',1)]:
        oc=m.findp(prefix);source=oc.component.bRepBodies.item(0)
        copy=tmp.copy(source.createForAssemblyContext(oc))
        assert tmp.booleanOperation(copy,clip,adsk.fusion.BooleanTypes.IntersectionBooleanType)
        assert copy.isValid and copy.isSolid and copy.faces.count
        selected.append({'name':oc.component.name,'body':copy,'opacity':opacity,'appearance':source.appearance})
    doc=app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    d=adsk.fusion.Design.cast(app.activeProduct)
    d.designType=adsk.fusion.DesignTypes.DirectDesignType
    d.rootComponent.attributes.add('Phase27','source',
        f"Saved pop!calc v{exports['version']},{exports['parameters']} parameters/{exports['timeline']} entries; exact cropped BReps")
    records={}
    for item in selected:
        oc=d.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        oc.component.name=item['name']
        b=oc.component.bRepBodies.add(item['body'])
        b.name=item['name'];b.opacity=item['opacity']
        if item['appearance']:
            b.appearance=d.appearances.addByCopy(item['appearance'],'INSPECTION_'+item['name'])
        records[item['name']]=oc
    vp=app.activeViewport;c=vp.camera;c.isPerspective=False
    c.eye=adsk.core.Point3D.create(-2,6,2.5);c.target=adsk.core.Point3D.create(.55,7.5,.45)
    c.upVector=adsk.core.Vector3D.create(0,0,1);c.isFitView=False;c.viewExtents=2.4
    vp.camera=c;adsk.doEvents();vp.refresh()
    closed=OUT/'keeper-installed-native-cutaway.png'
    assert vp.saveAsImageFile(str(closed),1400,1000)
    native=OUT/'DERIVED-guide-keeper-inspection-cutaway.f3d'
    assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(native)))
    keeper=next(oc for name,oc in records.items() if name.startswith('P27_LEFT'))
    records['Rear_Shell'].isLightBulbOn=False
    records['popcalc_PCB'].isLightBulbOn=False
    mat=adsk.core.Matrix3D.create();mat.translation=adsk.core.Vector3D.create(.4,0,0)
    keeper.transform2=mat;adsk.doEvents();vp.refresh()
    released=OUT/'keeper-released-native-cutaway.png'
    assert vp.saveAsImageFile(str(released),1400,1000)
    product.activate();doc.close(False)
    assert not product.isModified
    report={'source_document':product.name,'source_version':exports['version'],'source_parameters':exports['parameters'],'source_timeline':exports['timeline'],
            'native_inspection':str(native),'installed_image':str(closed),'released_image':str(released),
            'crop_mm':[0,71,.6,14,79,8],'release_x_mm':4,'source_modified':False,
            'scope':'Exact native cutaway with inspection transparency; rear and PCB omitted in released view. Not a replacement parametric product or physical test.'}
    (OUT/'views.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report))
