"""Editable Phase 16 candidate, reusing Phase 5 solids and actual saved PCB outlines.

Run with .venv-cad/Scripts/python.exe. CAD checks are not physical validation.
"""
from pathlib import Path
import csv
import hashlib
import json
import sys
import copy
import math
import cadquery as cq

HERE = Path(__file__).resolve().parent
HW = HERE.parents[1]
sys.path.insert(0, str(HW / 'mechanical/cad'))
import model as legacy


def build(parameters=None):
    p = copy.deepcopy(parameters or json.loads((HERE/'parameters.json').read_text()))
    if p['external']['plan_corner_radius'] != 0:
        raise ValueError('Approved exterior corners must remain square')
    previous = legacy.P
    legacy.P = p
    try:
        fixed, parts, cap, envelopes = legacy.model()
    finally:
        legacy.P = previous
    b = legacy.box
    # Corrections apply only in this new candidate, never overwrite Phase 5/10.
    depth = p['phase16']['display_carrier_depth']
    parts['display_carrier'] = b(2.8,8.7,1,89.4,54,depth).cut(b(3.3,9.2,.9,88.4,53,depth+.2))
    parts['display_carrier'] = parts['display_carrier'].cut(b(91.6,28,3.8,1,16.5,1.5))
    clearance=p['phase16']['camera_guide_clearance']; z=p['phase16']['camera_guide_front_z']
    parts['camera_guides'] = legacy.compound([
        b(59-clearance-2,1.5,z,2,25.5,13.1-z),
        b(85+clearance,1.5,z,2,25.5,13.1-z),
        b(59-clearance,24+clearance,z,26+2*clearance,2.6,13.1-z)])
    # Real shell geometry inside the retained unselected camera bounding volume.
    # Rear lens points toward increasing device Z, away from the front keypad.
    x,y,z,w,h,d=p['camera']['box']
    housing=b(x,y,z,w,h,d).cut(b(x+.8,y+.8,z+.8,w-1.6,h-1.6,d-1.6))
    housing=housing.cut(legacy.cylinder(x+w/2,y+p['camera']['lens_center_y'],z+d-1,
                                        p['camera']['lens_radius'],2))
    parts['camera_UNSELECTED']=housing
    # Derive every board polygon from reopened KiCad board data, not a traced picture.
    contract=json.loads((HW/'rev1/board-contract.json').read_text())
    for name, item in contract['boards'].items():
        old={'main':'main_pcb_PLACEHOLDER','keyboard':'keyboard_pcb_PLACEHOLDER',
             'usb':'usb_board_PLACEHOLDER','service':'service_board_PLACEHOLDER'}[name]
        shape=cq.Workplane('XY').polyline(item['outline']).close().extrude(item['thickness_mm']).translate((0,0,item['device_z_mm'])).val()
        delta=shape.cut(parts[old]).Volume()+parts[old].cut(shape).Volume()
        if delta>1e-4: raise ValueError(f'{name}: native outline diverges from mechanical source: {delta}')
        parts[old]=shape
        if name in ('main','usb'):
            for placed in item.get('placements',[]):
                ref=placed['reference'];x,y,w,h=placed['bbox_xy_mm']
                if ref not in ('U3','R6','R7','F1'):continue
                # Conservative height allocation, not a supplier dimensional approval.
                allocation=3.1 if ref=='F1' else 2.0 if ref=='U3' else 1.0
                z=item['device_z_mm']+item['thickness_mm'] if ref=='F1' else item['device_z_mm']-allocation
                parts[f'{ref}_HEIGHT_ALLOCATION']=b(x,y,z,w,h,allocation)
    return p,fixed,parts,cap,envelopes


def main():
    p,fixed,parts,cap,envelopes=build()
    out=HERE/'exports';out.mkdir(exist_ok=True)
    shapes={**fixed,**parts,'lower_end_cap':cap}
    for name,s in shapes.items():
        assert s.isValid(), name
        cq.exporters.export(s,str(out/f'{name}.step'))
    assembled=legacy.compound(shapes.values())
    cq.exporters.export(assembled,str(out/'popcalc_assembly.step'))
    # Layered exploded view uses translation only; no claim of collision-free removal.
    exploded={n:s.translate((0,0,i*3)) for i,(n,s) in enumerate(shapes.items())}
    cq.exporters.export(legacy.compound(exploded.values()),str(out/'exploded_REFERENCE.step'))
    for axis,value in [('x',47.5),('y',38),('y',104),('y',145)]:
        slab=legacy.box(value-.05,-30,-2,.1,250,30) if axis=='x' else legacy.box(-2,value-.05,-2,100,.1,30)
        cq.exporters.export(assembled.intersect(slab),str(out/f'section_{axis}_{value}.step'))
    reports={'classification':'PARAMETRIC SOURCE / CAD CANDIDATE; native Fusion not executed',
             'parameters_sha256':hashlib.sha256((HERE/'parameters.json').read_bytes()).hexdigest(),
             'board_contract_sha256':hashlib.sha256((HW/'rev1/board-contract.json').read_bytes()).hexdigest(),
             'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'units':'mm','physical_validation':False,'key_count':len(legacy.KEYS),
             'approved_key_sha256':hashlib.sha256(legacy.KEY_PATH.read_bytes()).hexdigest(),
             'master_dimensions':legacy.dimensions(assembled),'seated_collisions':legacy.collisions(shapes),
             'insertion':[],'seating':[],'camera':[],'STEP_reopened':[]}
    for offset in [0,1,5,10,25,50,75,100,125,150,175,180]:
        moved=legacy.state(parts,offset_y=offset,recess=p['seating']['recess_travel'])
        reports['insertion'].append({'offset_y':offset,'sleeve_collisions':legacy.collisions({**fixed,**moved})})
    for recess in [0,.2,.4,.6,.8,1,1.2]:
        reports['seating'].append({'recess':recess,'collisions':legacy.collisions({**fixed,**legacy.state(parts,recess=recess)})})
    for travel in [0,2,4,6,8,10,12]:
        reports['camera'].append({'travel':travel,'collisions':legacy.collisions({**fixed,**legacy.state(parts,camera_travel=travel)})})
    reports['swollen_pack_collisions']=legacy.collisions({**shapes,'battery_MAX_PROCUREMENT':envelopes['battery_swollen']})
    for path in sorted(out.glob('*.step')):
        solid=cq.importers.importStep(str(path)).val();assert solid.isValid(),path
        if path.stem in shapes:
            expected=shapes[path.stem]
            assert abs(solid.Volume()-expected.Volume()) < max(.001,expected.Volume()*1e-6),path
            assert max(abs(a-b) for a,b in zip(legacy.dimensions(solid)['size'],legacy.dimensions(expected)['size']))<1e-5,path
        reports['STEP_reopened'].append({'file':path.name,'valid':True,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    # Sensitivity assumptions are carried forward, not manufactured tolerances.
    reports['tolerance_candidates']=[
        {'fit':'display carrier to main, recessed','nominal_mm':6.6-(1+p['phase16']['display_carrier_depth']+1.2),'assumed_errors_mm':.30},
        {'fit':'key stem to switch+solder','nominal_mm':3-.85-p['keyboard']['stem_end_z'],'assumed_errors_mm':.15},
        {'fit':'camera guide to recessed display carrier','nominal_mm':p['phase16']['camera_guide_front_z']-(1+p['phase16']['display_carrier_depth']+1.2),'assumed_errors_mm':.20},
        {'fit':'keycap radial alignment','nominal_mm':p['keyboard']['aperture_diameter_increase']/2,'assumed_errors_mm':.225}]
    for row in reports['tolerance_candidates']: row['residual_mm']=round(row['nominal_mm']-row['assumed_errors_mm'],5)
    reports['key_retention']={'nominal_radial_flange_overlap_mm':(p['keyboard']['flange_diameter_increase']-p['keyboard']['aperture_diameter_increase'])/2,
                              'qualification':'0.6 mm hole allowance retains original 0.8 mm flange allowance; 0.1 mm nominal radial overlap. A 1.2 mm flange candidate collided at 12 mm pitch and was rejected. Retention strength/travel need coupons.'}
    assert reports['key_retention']['nominal_radial_flange_overlap_mm']>.09
    gaps=[];ligaments=[]
    for i,a in enumerate(legacy.KEYS):
        for bkey in legacy.KEYS[i+1:]:
            distance=math.hypot(a['x']+a['width']/2-bkey['x']-bkey['width']/2,a['y']+a['height']/2-bkey['y']-bkey['height']/2)
            gaps.append(distance-(a['width']+bkey['width'])/2-p['keyboard']['flange_diameter_increase'])
            ligaments.append(distance-(a['width']+bkey['width'])/2-p['keyboard']['aperture_diameter_increase'])
    reports['key_retention'].update(min_nominal_flange_gap_mm=min(gaps),min_nominal_hole_ligament_mm=min(ligaments))
    assert min(gaps)>0 and min(ligaments)>0
    # Test a source parameter variation without silently changing approved defaults.
    altered=copy.deepcopy(p);altered['external']['depth']=14.2
    _,changed,_,_,_=build(altered)
    reports['parameter_test']={'parameter':'external.depth','test_value_mm':14.2,'sleeve_depth_mm':legacy.dimensions(changed['sleeve'])['size'][2],
                               'scope':'temporary source recompute only; production default remains 14 mm; internal fit not approved'}
    (HERE/'validation.json').write_text(json.dumps(reports,indent=2)+'\n')
    (HERE/'component-manifest.json').write_text(json.dumps({n:{'step':f'exports/{n}.step','box':legacy.dimensions(s)} for n,s in shapes.items()},indent=2)+'\n')
    print(json.dumps({k:reports[k] for k in ('classification','key_count','master_dimensions','seated_collisions','tolerance_candidates','parameter_test')},indent=2))


if __name__=='__main__':main()
