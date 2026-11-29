"""Compare new ELECTRONICS envelopes to frozen Phase16 solids, without modelling a case.

Only reads prior mechanical STEP files. Never imports/executes an enclosure builder,
recomputes its parameters, or exports an enclosure/whole-device assembly.
Run with .venv-cad/Scripts/python.exe.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import hashlib
import itertools
import json
import cadquery as cq

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17';M=HW/'mechanical/fusion360'
review=json.loads((V/'candidate-review.json').read_text())
manifest=json.loads((M/'component-manifest.json').read_text())
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
inputs={str((M/'component-manifest.json').relative_to(HW)):sha(M/'component-manifest.json')}
frozen={}
for name,item in manifest.items():
    path=M/item['step'];inputs[str(path.relative_to(HW))]=sha(path)
    frozen[name]=cq.importers.importStep(str(path)).val()
    assert frozen[name].isValid(),name
new={}
for item in review['new_support_placements']:
    x,y,z,w,h,d=item['box_mm']
    new[item['reference']]=cq.Workplane('XY').box(w,h,d,centered=False).translate((x,y,z)).val()
def overlap(a,b):
    ba,bb=a.BoundingBox(),b.BoundingBox()
    if ba.xmax<=bb.xmin or bb.xmax<=ba.xmin or ba.ymax<=bb.ymin or bb.ymax<=ba.ymin or ba.zmax<=bb.zmin or bb.zmax<=ba.zmin:return 0
    return a.intersect(b).Volume()
collisions=[]
for (an,a),(bn,b) in itertools.combinations(new.items(),2):
    volume=overlap(a,b)
    if volume>1e-5:collisions.append({'new':an,'other_new':bn,'mm3':volume})
for an,a in new.items():
    for bn,b in frozen.items():
        volume=overlap(a,b)
        if volume>1e-5:collisions.append({'new':an,'frozen':bn,'mm3':volume})
floating={'keyboard_pcb_PLACEHOLDER','keyboard_carrier','keycaps_49','switches_max_ENVELOPE',
          'diodes_front_ENVELOPE','display_carrier','lcd_MAX','protective_lens_ASSUMED','key_board_connector_UNSELECTED'}
seating=[];camera=[];insertion=[]
for recess in [0,.2,.4,.6,.8,1,1.2]:
    hits=[]
    for an,a in new.items():
        for bn in floating:
            volume=overlap(a,frozen[bn].translate((0,0,recess)))
            if volume>1e-5:hits.append([an,bn,volume])
    seating.append({'recess_mm':recess,'collisions':hits})
for travel in [0,2,4,6,8,10,12]:
    b=frozen['camera_UNSELECTED'].translate((0,-travel,0))
    camera.append({'travel_mm':travel,'collisions':[[an,volume] for an,a in new.items() if (volume:=overlap(a,b))>1e-5]})
for offset in [0,1,5,10,25,50,75,100,125,150,175,180]:
    insertion.append({'offset_y_mm':offset,'collisions':[[an,volume] for an,a in new.items()
                      if (volume:=overlap(a.translate((0,offset,0)),frozen['sleeve']))>1e-5]})
assert all(sha(HW/name)==value for name,value in inputs.items()),'Frozen mechanical input changed'
report={'candidate_sha256':review['candidate_sha256'],'physical_validation':False,'new_envelopes':len(new),
        'enclosure_geometry_generated':False,'frozen_inputs_sha256':inputs,'seated_collisions':collisions,
        'seating':seating,'camera':camera,'insertion_against_frozen_sleeve':insertion,
        'scope':'Only new support components versus previously exported rigid geometry; not a full assembly/motion/force/cable validation.',
        'max_new_component_z_mm':max(s.BoundingBox().zmax for s in new.values())}
(V/'packaging-check.json').write_text(json.dumps(report,indent=2)+'\n')
assert not collisions,collisions
assert all(not row['collisions'] for row in seating+camera+insertion)
print('PASS:',len(new),'new electronics allocations; frozen STEP inputs unchanged; sampled paths clear')
