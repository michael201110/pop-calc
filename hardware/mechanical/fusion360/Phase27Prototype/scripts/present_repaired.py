"""Capture actual repaired native geometry, restoring its closed state."""
import sys
import json
from pathlib import Path
import adsk.core
ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=ROOT/'hardware/mechanical/fusion360/Phase27Prototype'
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();vp=m.app.activeViewport
    def shot(name,eye,target,up=(0,-1,0),extent=None,fit=False):
        ca=vp.camera;ca.isPerspective=False
        ca.eye=adsk.core.Point3D.create(*[v/10 for v in eye])
        ca.target=adsk.core.Point3D.create(*[v/10 for v in target])
        ca.upVector=adsk.core.Vector3D.create(*up);ca.isFitView=fit
        if extent is not None:ca.viewExtents=extent/10
        vp.camera=ca;adsk.doEvents()
        assert vp.saveAsImageFile(str(OUT/'views'/(name+'.png')),1400,1400)
    m.drive(0);m.button(0)
    shot('01-calculator-closed',(220,-180,-330),(47.5,90,7),fit=True)
    rear=m.findp('Rear_Shell');was=rear.isLightBulbOn;rear.isLightBulbOn=False
    shot('02-camera-repaired-mounts',(135,45,120),(80,41,9),extent=40)
    shot('03-camera-flex-clamps',(80,10,130),(73,30,10),extent=35)
    rear.isLightBulbOn=was
    m.drive(12);m.button(0)
    shot('04-camera-deployed',(150,-100,100),(74,0,9),extent=55)
    m.drive(0);m.button(0)
    shot('05-final-calculator',(220,-180,-330),(47.5,90,7),fit=True)
    assert m.d.computeAll() and not m.errors(),m.errors()
    assert not m.hits(m.physical())
    (OUT/'reports/presentation.json').write_text(json.dumps({'camera_restored_mm':m.n('lift_position'),
         'power_restored_mm':m.n('power_press_study'),'rear_restored':rear.isLightBulbOn==was,
         'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,'recomputed':True,
         'errors':m.errors(),'physical_testing':False},indent=2))
    print('Captured actual native repaired geometry; closed camera/button/visibility restored and recomputed')
