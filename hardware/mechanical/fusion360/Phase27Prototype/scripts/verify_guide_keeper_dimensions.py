"""Measure actual native faces and exercise the new driving dimensions.

Updates and restores only the keeper depth. Does not hide the existing battery
collision or turn nominal switch travel into permitted maximum overtravel.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path
import adsk.core

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-keepers')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def signature(m):
    return {o.fullPathName:{'bounds':m.bbox(o),'volumes':[b.volume*1000 for b in o.component.bRepBodies]}
            for o in m.physical()}


def run(_context: str):
    m=Power();d=m.d;doc=m.app.activeDocument
    construction=json.loads((OUT/'construction.json').read_text(encoding='utf8'))
    assert doc.dataFile.name=='pop!calc'
    assert d.userParameters.count==208 and d.timeline.count==construction['timeline']
    assert not m.errors(),m.errors()
    front=m.findp('Front_Shell');rear=m.findp('Rear_Shell');pcb=m.findp('popcalc_PCB')
    pcbbody=pcb.component.bRepBodies.item(0).createForAssemblyContext(pcb)
    keepers=[o for o in m.physical() if o.component.name.startswith('P27_')]
    assert len(keepers)==6
    guide=m.findp('P26_KEYED_GUIDE')
    mm=m.app.measureManager
    def distance(a,b):return mm.measureMinimumDistance(a,b).value*10
    clearances=[]
    for o in keepers:
        g=distance(o,guide)
        f=distance(o,front)
        r=distance(o,rear)
        assert abs(g-.02)<1e-5,(o.fullPathName,g)
        assert abs(f-.02)<1e-5,(o.fullPathName,f)
        assert abs(r-.1)<1e-5,(o.fullPathName,r)
        clearances.append({'path':o.fullPathName,'guide_mm':g,'channel_mm':f,'rear_pin_mm':r,
                           'bounds_mm':m.bbox(o),'volume_mm3':sum(b.volume*1000 for b in o.component.bRepBodies)})
    def measure_faces():
        roofs=[];spines=[]
        roof=m.n('guide_keeper_roof_top')
        for y in construction['keeper_station_y_mm']:
            for x in [4,91]:
                ff=[face for face in front.component.bRepBodies.item(0).faces
                    if abs(m.bbox(face)[2]-roof)<1e-5 and abs(m.bbox(face)[5]-roof)<1e-5
                    and m.bbox(face)[0]<x<m.bbox(face)[3] and m.bbox(face)[1]<y<m.bbox(face)[4]]
                assert ff,(x,y,roof)
                value=min(distance(face.createForAssemblyContext(front),pcbbody) for face in ff)
                assert abs(value-(m.bbox(pcb)[2]-roof))<1e-5,(x,y,value)
                roofs.append({'x_station_mm':x,'y_station_mm':y,'gap_mm':value})
            for x in [4.5,90.5]:
                ff=[face for face in rear.component.bRepBodies.item(0).faces
                    if abs(m.bbox(face)[0]-x)<1e-5 and abs(m.bbox(face)[3]-x)<1e-5
                    and m.bbox(face)[1]<y<m.bbox(face)[4]
                    and m.bbox(face)[2]<6.555 and m.bbox(face)[5]>5.045]
                assert ff,(x,y)
                value=min(distance(face.createForAssemblyContext(rear),pcbbody) for face in ff)
                assert abs(value-.5)<1e-5,(x,y,value)
                spines.append({'x_face_mm':x,'y_station_mm':y,'gap_mm':value})
        return roofs,spines
    roofs,spines=measure_faces()
    original=signature(m)
    p=d.userParameters.itemByName('guide_keeper_depth')
    assert abs(p.value*10-.6)<1e-6
    p.expression='.65 mm'
    assert d.computeAll() and not m.errors(),m.errors()
    for o in keepers:
        assert abs(sum(b.volume*1000 for b in o.component.bRepBodies)-6.396)<1e-4
    changed_roofs,_=measure_faces()
    assert all(abs(v['gap_mm']-.655)<1e-5 for v in changed_roofs)
    p.expression='.6 mm'
    assert d.computeAll() and not m.errors(),m.errors()
    restored=signature(m)
    assert set(original)==set(restored)
    max_delta=0
    for path,item in original.items():
        other=restored[path]
        delta=max([abs(a-b) for a,b in zip(item['bounds'],other['bounds'])]+[
                   abs(a-b) for a,b in zip(item['volumes'],other['volumes'])])
        assert delta<1e-4,(path,delta)
        max_delta=max(max_delta,delta)
    assert not m.hits(m.physical())
    battery=m.findp('Battery_6p5mm')
    battery_hits=m.hits([battery,rear,pcb])
    assert len(battery_hits)==1 and abs(battery_hits[0]['overlap_mm3']-1350)<.01,battery_hits
    copper=json.loads(Path(r'D:/popcalc-offload/phase27-pcb-mechanical-datum/switch-copper-validation.json').read_text(encoding='utf8'))
    assert hashlib.sha256((ROOT/'hardware/popcalc.kicad_pcb').read_bytes()).hexdigest()==copper['pcb_sha256']
    source_transform=pcb.transform2.asArray()
    assert abs(source_transform[3]*10+50.3)<1e-6 and abs(source_transform[7]*10+9.33)<1e-6
    # These are component-height reservations, not copper keepouts or permission
    # to modify the board. The gross gap excludes solder and required clearance.
    rows=[]
    for y in construction['keeper_station_y_mm']:
        for side,x1,x2 in [('LEFT',5,5.8),('RIGHT',89.2,90)]:
            rows.append({'region':f'GUIDE_CHANNEL_{side}_Y{y}',
                         'device_x_min_mm':x1,'device_x_max_mm':x2,
                         'device_y_min_mm':y-2,'device_y_max_mm':y+2,
                         'kicad_x_min_mm':x1+50.3,'kicad_x_max_mm':x2+50.3,
                         'kicad_y_min_mm':y-2+9.33,'kicad_y_max_mm':y+2+9.33,
                         'component_side':'F.Cu',
                         'gross_copper_to_channel_gap_mm':5.01-m.n('guide_keeper_roof_top'),
                         'status':'PROPOSED mechanical height reservation; keep components clear pending stack/tolerance review; copper routing not prohibited'})
    with (OUT/'pcb-component-height-reservations.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    result={'result':'NATIVE NOMINAL GEOMETRY CHECKS PASS; NOT PHYSICAL QUALIFICATION',
            'source_candidate_sha256':construction['candidate_sha256'],
            'parameters':d.userParameters.count,'timeline':d.timeline.count,
            'keepers':clearances,'roof_to_substrate':roofs,'rear_spine_to_pcb_side':spines,
            'parameter_edit':{'parameter':'guide_keeper_depth','from_mm':.6,'to_mm':.65,'restored_mm':.6,
                              'changed_roof_gaps':changed_roofs,'max_restored_geometry_delta':max_delta},
            'battery_study_interferences_retained':battery_hits,
            'nominal_guide_plus_slot_freeplay_mm':.04,'nominal_key_stop_plus_freeplay_mm':.24,
            'nominal_gap_plus_switch_stroke_using_existing_solder_study_mm':copper['nominal_rest_gap_mm']+m.n('switch_nominal_travel'),
            'pcb_component_height_reservations':rows,
            'switch_overtravel_qualified':False,'retention_strength_qualified':False,
            'physical_tested':False,'pcb_modified':False,
            'limits':['0.02mm fits require real process measurements/finishing; not an FDM capability assertion',
                      '0.24mm stop bound is not an allowed Panasonic switch overtravel rating',
                      'Perforated guide deflection, blade force, pin strength, wear and service life require specimens']}
    (OUT/'dimensions.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['keepers','roof_to_substrate','rear_spine_to_pcb_side','parameter_edit']}))
