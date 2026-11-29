"""Correct zero-ligament camera mounting features in the existing native model.

Does not select fasteners, resize the cable channel, move PCB parts or modify
shells. Small added ligaments remain unqualified for strength and printing.
"""
import sys
import json
from pathlib import Path
import adsk.core

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=ROOT/'hardware/mechanical/fusion360/Phase27Prototype'
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power()
    assert m.app.activeDocument.dataFile.name=='pop!calc' and not m.app.activeDocument.isModified
    assert m.d.userParameters.count==188
    m.param('camera_mount_ear_extension','.5 mm','Eliminate screw-hole/edge tangency; strength remains unqualified')
    m.param('camera_clamp_outer_extension','.6 mm','Add material outward only; original cable channel retained')
    m.param('camera_clamp_screw_shift','.3 mm','Move paired cap/base holes outward to eliminate channel tangency')
    changed=[]
    frame=m.findp('01_support_frame').component
    for sk in frame.sketches:
        if sk.name.startswith('P26 camera frame removable mounting ear profile'):
            dim=next(d for d in sk.sketchDimensions if abs(d.parameter.value*10-6)<1e-6)
            changed.append({'name':dim.parameter.name,'before':dim.parameter.expression,
                            'after':'6 mm + camera_mount_ear_extension'})
            dim.parameter.expression=changed[-1]['after']
    assert len(changed)==2
    for prefix in ['13_fixed_flex_clamp_base','13_moving_flex_clamp_base',
                   '14_fixed_flex_clamp_cap','14_moving_flex_clamp_cap']:
        c=m.findp(prefix).component
        count=0
        for sk in c.sketches:
            main=sk.name.startswith(('Strain-relief clamp base','Removable clamp cap'))
            side=sk.name.startswith('Clamp side wall')
            for dim in sk.sketchDimensions:
                p=dim.parameter;e=p.expression;after=None
                if (main or side) and e=='camera_center_x - 5 mm':
                    after='camera_center_x - 5 mm - camera_clamp_outer_extension'
                elif main and e=='10 mm':
                    after='10 mm + 2 * camera_clamp_outer_extension'
                elif side and e=='5 mm - cable_width / 2 - cable_clearance':
                    after='5 mm - cable_width / 2 - cable_clearance + camera_clamp_outer_extension'
                elif e=='camera_center_x - 4 mm':
                    after='camera_center_x - 4 mm - camera_clamp_screw_shift'
                elif e=='camera_center_x + 4 mm':
                    after='camera_center_x + 4 mm + camera_clamp_screw_shift'
                if after:
                    changed.append({'component':c.name,'name':p.name,'before':e,'after':after})
                    p.expression=after;count+=1
        assert count==(7 if prefix.startswith('13_') else 4),(prefix,count)
    m.drive(0);m.button(0)
    assert not m.errors(),m.errors()
    hh=m.hits(m.physical());assert not hh,hh
    old=json.loads((OUT/'reports/current-native-audit.json').read_text())
    altered={'01_support_frame_PROVISIONAL','13_fixed_flex_clamp_base','13_moving_flex_clamp_base',
             '14_fixed_flex_clamp_cap','14_moving_flex_clamp_cap'}
    now={o.fullPathName:o for o in m.physical()}
    for item in old['physical_items']:
        if item['name'] in altered:continue
        o=now[item['path']]
        assert max(abs(a-b) for a,b in zip(m.bbox(o),item['bbox_mm']))<.001,item['name']
        assert max(abs(a-b.volume*1000) for a,b in zip(item['body_volumes_mm3'],o.component.bRepBodies))<.001,item['name']
    report={'changed_dimensions':changed,'modified_parts':sorted(altered),
            'camera_ear_minimum_ligament_mm':.5,
            'clamp_bore_to_channel_ligament_mm':.3,'clamp_bore_to_outer_edge_ligament_mm':.55,
            'cable_channel_unchanged':True,'PCB_and_shells_and_keys_unchanged':True,
            'other_physical_parts_preserved':True,'parameters':m.d.userParameters.count,
            'timeline':m.d.timeline.count,'errors':m.errors(),'interferences':hh,
            'qualification':'Nominal native solid correction; no fastener, strength, fatigue or manufacturing qualification'}
    (OUT/'reports/print-geometry-repair.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='changed_dimensions'}))
