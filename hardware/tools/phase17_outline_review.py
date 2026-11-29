"""Explain the existing PCB outline; generates a PCB diagram, never an enclosure.

No alternate board/CAD geometry is saved and no component position is changed.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import hashlib
import json

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17'
contract=json.loads((HW/'rev1/board-contract.json').read_text());board=contract['boards']['main']
q=board['outline'];area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(q,q[1:]+q[:1])))/2
notches=[{'name':'Camera + guides/flex reservation','rectangle_mm':[49,14,41,17],
          'status':'Unselected camera and mechanism; conservative provisional allowance'},
         {'name':'Display flex pocket','rectangle_mm':[77,31,13,13.5],
          'status':'Panel/FPC/mate and bend limits remain provisional'},
         {'name':'Keyboard flex passage','rectangle_mm':[77,56,13,7],
          'status':'Inter-board connector/cable not selected; provisional passage'}]
for r in notches:r['removed_area_mm2']=r['rectangle_mm'][2]*r['rectangle_mm'][3]
assert abs(area+sum(r['removed_area_mm2'] for r in notches)-85*49)<1e-6
report={'source':'hardware/popcalc.kicad_pcb','source_sha256':hashlib.sha256((HW/'popcalc.kicad_pcb').read_bytes()).hexdigest(),
        'bounding_rectangle_mm':[5,14,85,49],'bounding_area_mm2':85*49,'PCB_area_mm2':area,
        'removed_area_mm2':85*49-area,'notches':notches,'outline_changed':False,'enclosure_generated':False,
        'conclusion':'Shape is inherited packaging, not an ESP32 electrical requirement. No notch has final supplier/mechanism qualification; revisit size and board architecture in Fusion.',
        'manufacturing_gate':'Fabricator routing tool radii, edge clearances, reference continuity and structural/assembly fit need review before release.'}
(V/'outline-rationale.json').write_text(json.dumps(report,indent=2)+'\n')
points=' '.join(f'{x},{y}' for x,y in q)
colours=['#f7c587','#a9d7fb','#b6e4c7']
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="640" viewBox="-2 0 178 98">',
     '<rect x="-2" y="0" width="178" height="98" fill="white"/>',
     '<g font-family="Arial,sans-serif" fill="#172632">',
     '<text x="5" y="6" font-size="3.5">Main PCB: why the stepped outline exists</text>',
     '<text x="5" y="11" font-size="2.3">PCB diagram only. All three clearance reservations are provisional.</text>',
     f'<polygon points="{points}" fill="#eef2f5" stroke="#263b4a" stroke-width=".4"/>',
     '<rect x="5" y="14" width="85" height="49" fill="none" stroke="#75848e" stroke-width=".2" stroke-dasharray="1,1"/>',
     '<rect x="8" y="31" width="25" height="25" fill="#d5dfe6" stroke="#526777" stroke-width=".2"/>',
     '<text x="11" y="43" font-size="2.4">ESP32-P4</text><text x="11" y="47" font-size="2.4">module</text>']
for i,r in enumerate(notches):
    x,y,w,h=r['rectangle_mm'];label_y=[22,43,64][i]
    svg.extend([f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{colours[i]}" stroke="#526777" stroke-width=".2"/>',
                f'<path d="M {x+w/2},{y+h/2} L 96,{label_y-1} L 100,{label_y-1}" fill="none" stroke="#526777" stroke-width=".25"/>',
                f'<text x="102" y="{label_y}" font-size="2.5">{r["name"]}</text>',
                f'<text x="102" y="{label_y+4}" font-size="2.2">{w:g} x {h:g} mm removed</text>'])
svg.extend([f'<text x="5" y="73" font-size="2.5">85 x 49 mm bounding rectangle; {area:g} mm2 remaining PCB</text>',
            '<text x="5" y="79" font-size="2.3">The right-side tab reserves a keyboard connector mounting area.</text>',
            '<text x="5" y="85" font-size="2.3">Its mate is unselected. Cut-out sizes and even board separation remain review choices.</text>',
            '<text x="5" y="91" font-size="2.3">Enclosure and cartridge design changes will be made inside Fusion only.</text></g></svg>'])
(V/'outline-rationale.svg').write_text('\n'.join(svg)+'\n',encoding='utf8')
print('PCB outline unchanged;',round((85*49-area)/(85*49)*100,1),'% of its bounding rectangle reserved for packaging')
