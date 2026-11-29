"""Probe real keeper/pin solids for registration error; native Fusion only.

Detached temporary BRep copies do not change the saved calculator. Positions
are an engineering sensitivity study, not a qualified fabrication tolerance.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-fit')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();doc=m.app.activeDocument
    assert doc.dataFile.name=='pop!calc' and not doc.isModified
    assert not m.errors(),m.errors()
    modified=doc.isModified
    tmp=adsk.fusion.TemporaryBRepManager.get()
    rear=m.findp('Rear_Shell')
    rear_copy=tmp.copy(rear.component.bRepBodies.item(0).createForAssemblyContext(rear))
    keepers=[o for o in m.physical() if o.component.name.startswith('P27_')]
    assert len(keepers)==6
    results=[]
    for keeper in keepers:
        y=float(keeper.attributes.itemByName('Phase27','guide_keeper_y').value)
        side=keeper.attributes.itemByName('Phase27','guide_keeper_side').value
        x=4 if side=='LEFT' else 91
        # Use the actual pin only where it traverses the blade; exclude the
        # shoulder/backbone. All dimensions are checked against extracted solid.
        low=m.n('guide_keeper_lock_tip');high=m.n('guide_keeper_blade_bottom+guide_keeper_depth')
        cutter=tmp.createBox(adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create(x/10,y/10,(low+high)/20),
            adsk.core.Vector3D.create(1,0,0),adsk.core.Vector3D.create(0,1,0),
            .10002,.14002,(high-low)/10))
        pin=tmp.copy(rear_copy)
        assert tmp.booleanOperation(pin,cutter,adsk.fusion.BooleanTypes.IntersectionBooleanType)
        assert abs(pin.volume*1000-1*1.4*(high-low))<1e-5
        blade=tmp.copy(keeper.component.bRepBodies.item(0).createForAssemblyContext(keeper))
        probes=[]
        for axis,offset in [('y',v) for v in [-.41,-.39,-.3,-.15,-.11,-.09,0,.09,.11,.15,.3,.39,.41]]+[
                            ('x',v) for v in [-.11,-.09,.09,.11]]:
            moved=tmp.copy(pin)
            mt=adsk.core.Matrix3D.create()
            mt.translation=adsk.core.Vector3D.create(offset/10 if axis=='x' else 0,
                                                    offset/10 if axis=='y' else 0,0)
            assert tmp.transform(moved,mt)
            intersection=tmp.copy(blade)
            assert tmp.booleanOperation(intersection,moved,adsk.fusion.BooleanTypes.IntersectionBooleanType)
            volume=intersection.volume*1000 if intersection.faces.count else 0
            probes.append({'axis':axis,'pin_offset_mm':offset,'overlap_mm3':volume,
                           'positive_volume_interference':volume>1e-5})
        assert not next(v for v in probes if v['axis']=='y' and v['pin_offset_mm']==0)['positive_volume_interference']
        # X remains the withdrawal-lock direction. Sensitivity analysis must
        # detect the existing .10 mm limit, rather than disabling all pin contact.
        for p in probes:
            if p['axis']=='x':
                assert p['positive_volume_interference']==(abs(p['pin_offset_mm'])>.1),p
        results.append({'keeper':keeper.fullPathName,'station_y_mm':y,'side':side,
                        'actual_pin_slice_mm':[1,1.4,high-low],'probes':probes})
    assert doc.isModified==modified
    manifest=json.loads((ROOT/'hardware/mechanical/fusion360/Phase27Prototype/reports/current-exports.json').read_text())
    if manifest['version']!=doc.dataFile.versionNumber:
        manifest=json.loads(Path(r'D:/popcalc-offload/phase27-guide-pin-relief/exports.json').read_text())
    assert manifest['version']==doc.dataFile.versionNumber
    assert manifest['parameters']==m.d.userParameters.count and manifest['timeline']==m.d.timeline.count
    report={'result':'NATIVE EXACT-SOLID REGISTRATION SENSITIVITY MEASURED',
            'document':doc.name,'version':doc.dataFile.versionNumber,
            'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,
            'source_native_sha256':hashlib.sha256((ROOT/manifest['native']).read_bytes()).hexdigest(),
            'keepers':results,'source_modified':False,'physical_tested':False,
            'limits':['Local relative pin registration, not full rear-cover displacement',
                      'No material, strength, thermal or finished-process tolerance qualification',
                      'Existing vertical blade/channel fit and guide play are separate constraints']}
    OUT.mkdir(parents=True,exist_ok=True)
    dest=OUT/f'v{doc.dataFile.versionNumber}-pin-fit.json'
    dest.write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({'report':str(dest),'keepers':len(results),'probes':sum(len(r['probes']) for r in results),
                      'source_modified':False,'physical_tested':False}))
