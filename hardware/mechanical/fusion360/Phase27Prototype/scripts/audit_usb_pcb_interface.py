"""Read current native USB reservation and imported PCB datums, without edits."""
import json
from pathlib import Path
import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    doc = app.activeDocument
    d = adsk.fusion.Design.cast(app.activeProduct)
    assert doc.dataFile.id == 'urn:adsk.wipprod:dm.lineage:48iS-ZugTUeCWM-bcLYm7w'
    assert not doc.isModified and doc.dataFile.versionNumber == 12
    assert d.userParameters.count == 217 and d.timeline.count == 1706
    def bbox(entity):
        b = entity.preciseBoundingBox
        return [b.minPoint.x*10,b.minPoint.y*10,b.minPoint.z*10,
                b.maxPoint.x*10,b.maxPoint.y*10,b.maxPoint.z*10]
    occs = list(d.rootComponent.allOccurrences)
    usb = [o for o in occs if o.component.name == 'USB_C_MATING_AND_CABLE_RESERVE']
    pcb = [o for o in occs if o.component.name == 'popcalc_PCB']
    assert len(usb) == len(pcb) == 1
    out = dict(document=doc.name,version=12,parameters=217,timeline=1706,
               pcb_path=pcb[0].fullPathName,pcb_transform=pcb[0].transform2.asArray(),
               pcb_bounds_mm=bbox(pcb[0]),usb_path=usb[0].fullPathName,
               usb_bodies=[dict(name=b.name,bounds_mm=bbox(b)) for b in usb[0].bRepBodies],
               nominal_board_front_z_mm=d.userParameters.itemByName('pcb_front_z').value*10,
               nominal_board_thickness_mm=d.userParameters.itemByName('pcb_nominal_thickness').value*10,
               modified=False,physical_tested=False,
               limits=['USB bodies are existing bounding reservations, not exact connector solids.',
                       'Imported substrate datum and nominal finished stack are recorded separately.'])
    path=Path('D:/popcalc-offload/phase27-quilter-sync/usb-fusion-interface.json')
    path.write_text(json.dumps(out,indent=2),encoding='utf8')
    assert not doc.isModified
    print(json.dumps(out))
