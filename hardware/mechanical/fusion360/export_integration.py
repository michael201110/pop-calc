"""Reopen native KiCad STEP substrates and make explicitly labelled assembly envelopes."""
from pathlib import Path
import json
import hashlib
import cadquery as cq
import build_mechanical as m

HERE=Path(__file__).resolve().parent;HW=HERE.parents[1]
contract=json.loads((HW/'rev1/board-contract.json').read_text())
p,fixed,parts,cap,envelopes=m.build();reports={}
for name,item in contract['boards'].items():
    path=HW/f'rev1/step/{name}-board-kicad.step'
    raw=cq.importers.importStep(str(path)).val();assert raw.isValid()
    bbox=raw.BoundingBox();t=item['thickness_mm'];core=bbox.zlen
    # KiCad STEP has Y inverted and a substrate body excluding outer Cu/mask.
    # Centre that substrate within the conservative full-thickness PCB envelope.
    placed=raw.rotate((0,0,0),(1,0,0),180).translate((0,0,item['device_z_mm']+(t+core)/2))
    nominal=cq.Workplane('XY').polyline(item['outline']).close().extrude(t).translate((0,0,item['device_z_mm'])).val()
    outside=placed.cut(nominal).Volume();assert outside<1e-4,(name,outside)
    expected_area=nominal.Volume()/t;assert abs(raw.Volume()/core-expected_area)<1e-4
    cq.exporters.export(placed,str(HW/f'rev1/step/{name}-substrate-device.step'))
    assembly=[nominal]
    if name=='main':
        manufacturer=HW/'validation/phase6/manufacturer/esp32-p4-module_20250730.stp'
        module=cq.importers.importStep(str(manufacturer)).val();mb=module.BoundingBox()
        module=module.translate((8-mb.xmin,31-mb.ymin,8.3-mb.zmin))
        assembly.append(module)
        assembly.extend(s for n,s in parts.items() if n=='F1_HEIGHT_ALLOCATION')
    elif name=='keyboard':
        assembly.extend([parts['switches_max_ENVELOPE'],parts['diodes_front_ENVELOPE']])
    elif name=='usb':assembly.extend(s for n,s in parts.items() if n in ('U3_HEIGHT_ALLOCATION','R6_HEIGHT_ALLOCATION','R7_HEIGHT_ALLOCATION'))
    output=HW/f'rev1/step/{name}-assembly-REFERENCE.step'
    shape=m.legacy.compound(assembly);cq.exporters.export(shape,str(output))
    reopened=cq.importers.importStep(str(output)).val();assert reopened.isValid()
    assert abs(reopened.Volume()-shape.Volume())<max(.001,shape.Volume()*1e-6)
    reports[name]={'native_STEP_valid':True,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                   'nominal_board_thickness_mm':t,'exported_substrate_thickness_mm':core,
                   'substrate_outside_nominal_mm3':outside,'xy_area_matches':True,
                   'device_transform':'rotate X 180 degrees; translate Z=device_z+(nominal+substrate)/2',
                   'assembly_STEP_reopened':True,'assembly_file':str(output.relative_to(HW)),
                   'qualification':'Main includes manufacturer module STEP; keyboard switch/diode and USB heights are conservative envelopes. No unqualified connector model implied.'}
(HW/'rev1/validation/step-reopen.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(reports,indent=2))
