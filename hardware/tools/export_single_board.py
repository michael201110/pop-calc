"""CAD Python: validate/reorient PCB-only STEP; no enclosure or assembly geometry."""
from pathlib import Path
import hashlib
import json
import cadquery as cq

HW=Path(__file__).resolve().parents[1];S=HW/'rev1/phase17/single-board'
contract=json.loads((HW/'rev1/board-contract.json').read_text());item=contract['boards']['main']
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert contract['architecture']=='single-board' and item['device_z_mm'] is None
source=HW/'rev1/step/popcalc-unified-board-kicad.step';shape=cq.importers.importStep(str(source)).val();assert shape.isValid()
core=shape.BoundingBox().zlen;thickness=item['thickness_mm']
local=shape.rotate((0,0,0),(1,0,0),180).translate((0,0,(thickness+core)/2))
# This is a PCB-only collision envelope, NOT an enclosure or device placement.
nominal=cq.Workplane('XY').polyline(item['outline']).close().extrude(thickness).val()
assert local.cut(nominal).Volume()<1e-4
assert abs(shape.Volume()/core-nominal.Volume()/thickness)<1e-4
output=HW/'rev1/step/popcalc-unified-board-local.step';cq.exporters.export(local,str(output));again=cq.importers.importStep(str(output)).val()
assert again.isValid() and abs(again.Volume()-local.Volume())<.001
b=again.BoundingBox()
report={'pcb_sha256':sha(HW/'popcalc.kicad_pcb'),'native_STEP_sha256':sha(source),'local_STEP_sha256':sha(output),
    'native_valid':True,'local_reopened':True,'local_file':'rev1/step/popcalc-unified-board-local.step',
    'bounds_mm':[b.xmin,b.ymin,b.zmin,b.xlen,b.ylen,b.zlen],'nominal_board_thickness_mm':thickness,'native_substrate_thickness_mm':core,
    'device_z_mm':None,'enclosure_generated':False,'physical_fit_verified':False,
    'transform':'Rotate native board X180 degrees; centre substrate in local1.6 mm PCB envelope. Device height must be chosen in Fusion.'}
(S/'step-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('Single PCB STEP reopens; local dimensions checked; device Z/assembly fit deliberately unset')
