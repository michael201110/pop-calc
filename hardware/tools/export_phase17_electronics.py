"""PCB/electronics-only STEP handoff. No enclosure builder is imported or executed.

Uses the authoritative KiCad exports plus labelled conservative electronic-part
allocations. All device positions follow board-contract.json. Run with CAD Python.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import hashlib
import json
import cadquery as cq

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17';M=HW/'mechanical/fusion360'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
contract=json.loads((HW/'rev1/board-contract.json').read_text())
review=json.loads((V/'candidate-review.json').read_text())
assert contract['boards']['main']['sha256']==review['candidate_sha256']
frozen=json.loads((M/'component-manifest.json').read_text())
reports={};outputs=[]
def old_part(name):return cq.importers.importStep(str(M/frozen[name]['step'])).val()
def compound(shapes):return cq.Compound.makeCompound(list(shapes))
def bounds(shape):
    b=shape.BoundingBox();return [b.xmin,b.ymin,b.zmin,b.xlen,b.ylen,b.zlen]
for name,item in contract['boards'].items():
    source=HW/item['source'];assert sha(source)==item['sha256']
    path=HW/f'rev1/step/{name}-board-kicad.step'
    raw=cq.importers.importStep(str(path)).val();assert raw.isValid()
    core=raw.BoundingBox().zlen;t=item['thickness_mm'];z=item['device_z_mm']
    nominal=cq.Workplane('XY').polyline(item['outline']).close().extrude(t).translate((0,0,z)).val()
    placed=raw.rotate((0,0,0),(1,0,0),180).translate((0,0,z+(t+core)/2))
    outside=placed.cut(nominal).Volume();assert outside<1e-4,(name,outside)
    assert abs(raw.Volume()/core-nominal.Volume()/t)<1e-4,name
    pieces=[nominal];sources={}
    if name=='main':
        manufacturer=HW/'validation/phase6/manufacturer/esp32-p4-module_20250730.stp'
        module=cq.importers.importStep(str(manufacturer)).val();b=module.BoundingBox()
        pieces.append(module.translate((8-b.xmin,31-b.ymin,8.3-b.zmin)))
        sources[str(manufacturer.relative_to(HW))]=sha(manufacturer)
        pieces.append(old_part('F1_HEIGHT_ALLOCATION'))
        for allocation in review['new_support_placements']:
            x,y,az,w,h,d=allocation['box_mm']
            pieces.append(cq.Workplane('XY').box(w,h,d,centered=False).translate((x,y,az)).val())
    elif name=='keyboard':pieces.extend(old_part(n) for n in ('switches_max_ENVELOPE','diodes_front_ENVELOPE'))
    elif name=='usb':pieces.extend(old_part(n) for n in ('U3_HEIGHT_ALLOCATION','R6_HEIGHT_ALLOCATION','R7_HEIGHT_ALLOCATION'))
    for suffix,shape in [('substrate-device',placed),('assembly-REFERENCE',compound(pieces))]:
        output=HW/f'rev1/step/{name}-{suffix}.step'
        cq.exporters.export(shape,str(output));again=cq.importers.importStep(str(output)).val()
        assert again.isValid() and abs(again.Volume()-shape.Volume())<max(.001,shape.Volume()*1e-6),output
        assert max(abs(a-b) for a,b in zip(bounds(again),bounds(shape)))<1e-5,output
        outputs.append({'file':str(output.relative_to(HW)),'sha256':sha(output),'valid':True,'bounds_mm':bounds(again)})
    reports[name]={'native_STEP_valid':True,'source_sha256':sha(path),'pcb_sha256':sha(source),
        'nominal_board_thickness_mm':t,'exported_substrate_thickness_mm':core,
        'substrate_outside_nominal_mm3':outside,'xy_area_matches':True,
        'device_transform':'rotate X 180 degrees; translate Z=device_z+(nominal+substrate)/2',
        'assembly_STEP_reopened':True,'assembly_file':f'rev1/step/{name}-assembly-REFERENCE.step',
        'manufacturer_models':sources,'qualification':'Conservative electronic height envelopes remain unqualified; no enclosure generated.'}
report={'physical_validation':False,'enclosure_generated':False,'board_contract_sha256':sha(HW/'rev1/board-contract.json'),
        'boards':reports,'exports_reopened':outputs,'scope':'4 actual KiCad board substrates plus 4 labelled electronics references, 8 device-coordinate outputs. No whole-device/enclosure export.'}
(V/'electronics-step-validation.json').write_text(json.dumps(report,indent=2)+'\n')
(HW/'rev1/validation/step-reopen.json').write_text(json.dumps(reports,indent=2)+'\n')
print('PASS: 4 native board substrates + 8 reopened device-coordinate exports; no enclosure generated')
