"""Read-only native stop probes and source-bound switch-stack input capture.

The Panasonic0.65mm drawing height has general tolerance±0.1mm. Its0.15mm
stroke is nominal, not guaranteed closure travel or allowable compression.
"""
import hashlib
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-v12-key-stack')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power(); doc=m.app.activeDocument; d=m.d
    assert doc.dataFile.versionNumber==12 and not doc.isModified
    manifest=json.loads((ROOT/'hardware/mechanical/fusion360/Phase27Prototype/reports/current-exports.json').read_text())
    assert doc.dataFile.id==manifest['lineage']
    assert d.userParameters.count==217 and d.timeline.count==1706
    assert not m.errors(),m.errors()
    params={p.name:p.expression for p in d.userParameters}
    names=['pcb_front_z','key_contact_z','key_travel','key_cap_bottom','key_flange_depth',
           'guide_plate_z','guide_plate_depth','switch_nominal_height','switch_nominal_travel',
           'switch_solder_standoff_study','key_rest_gap_study','guide_keeper_contact_gap',
           'guide_keeper_vertical_gap','key_stem_diameter','key_stem_flat_width']
    dimensions={n:{'mm':m.n(n),'expression':d.userParameters.itemByName(n).expression} for n in names}
    copper_path=Path(r'D:/popcalc-offload/phase27-pcb-mechanical-datum/switch-copper-validation.json')
    copper=json.loads(copper_path.read_text())
    board_sha=hashlib.sha256((ROOT/'hardware/popcalc.kicad_pcb').read_bytes()).hexdigest()
    assert board_sha==copper['pcb_sha256']
    assert len(copper['switches'])==49
    assert all(abs(row['copper_front_z_mm']-5.01)<1e-8 for row in copper['switches'])
    tmp=adsk.fusion.TemporaryBRepManager.get()
    guide=m.findp('P26_KEYED_GUIDE')
    guide_body=tmp.copy(guide.component.bRepBodies.item(0).createForAssemblyContext(guide))
    keys=[]
    for o in m.root.allOccurrences:
        attr=(o.nativeObject or o).attributes.itemByName('Phase25','key_reference')
        if attr:
            keys.append((attr.value,o))
    assert len(keys)==49 and len({r for r,o in keys})==49
    float_mm=m.n('guide_keeper_contact_gap+guide_keeper_vertical_gap')
    records=[]
    for ref,o in keys:
        key_parts=[child for child in m.root.allOccurrences
                   if child.fullPathName.startswith(o.fullPathName+'+')
                   and child.component.name.startswith('KEYCAP_')]
        assert len(key_parts)==1,(ref,[c.fullPathName for c in key_parts])
        key_part=key_parts[0]
        assert key_part.component.bRepBodies.count==1
        body=tmp.copy(key_part.component.bRepBodies.item(0).createForAssemblyContext(key_part))
        probes=[]
        for guide_lift in [0,float_mm]:
            moved_guide=tmp.copy(guide_body); mt=adsk.core.Matrix3D.create()
            mt.translation=adsk.core.Vector3D.create(0,0,guide_lift/10)
            assert tmp.transform(moved_guide,mt)
            for extra,blocked in [(-.001,False),(.001,True)]:
                key=tmp.copy(body); mt=adsk.core.Matrix3D.create()
                press=m.n('key_travel')+guide_lift+extra
                mt.translation=adsk.core.Vector3D.create(0,0,press/10)
                assert tmp.transform(key,mt)
                overlap=tmp.copy(key)
                assert tmp.booleanOperation(overlap,moved_guide,adsk.fusion.BooleanTypes.IntersectionBooleanType)
                hit=overlap.faces.count>0 and overlap.volume>1e-10
                assert hit==blocked,(ref,guide_lift,press,overlap.volume*1000)
                probes.append({'guide_lift_mm':guide_lift,'key_press_mm':press,
                               'positive_volume_interference':hit,'overlap_mm3':overlap.volume*1000})
        records.append({'reference':ref,'path':o.fullPathName,'bounds_mm':m.bbox(o),'stop_probes':probes})
    assert {p.name:p.expression for p in d.userParameters}==params and not doc.isModified
    assert hashlib.sha256((ROOT/'hardware/popcalc.kicad_pcb').read_bytes()).hexdigest()==board_sha
    result={'result':'ALL49 NATIVE RIGID STOP BRACKETS VERIFIED; SWITCH STACK NOT QUALIFIED',
            'source':{'lineage':doc.dataFile.id,'version':12,'parameters':217,'timeline':1706,
                      'review_sha256':hashlib.sha256((ROOT/manifest['native']).read_bytes()).hexdigest(),
                      'pcb_sha256':board_sha,'copper_report_sha256':hashlib.sha256(copper_path.read_bytes()).hexdigest()},
            'dimensions':dimensions,'key_count':49,'probes':196,'keys':records,
            'copper_front_z_mm':5.01,'minimum_key_stop_mm':m.n('key_travel'),
            'maximum_geometric_key_stop_mm':m.n('key_travel')+float_mm,
            'switch_height_screen_mm':[.55,.75],
            'height_screen_basis':'Panasonic ANCTB15E202507 printed page3:0.65mm height and general dimension tolerance±0.1mm; not the terminal-width +0.15/-0.1 callout',
            'nominal_stroke_mm':.15,'allowed_compression_mm':None,'guaranteed_closure_stroke_mm':None,
            'solder_height_is_assumed':True,'physical_tested':False,'production_modified':False,
            'limits':['Native rigid stop probes omit deflection, wear and manufacturing variation',
                      'Copper datum reused from hash-bound actual KiCad STEP/pad comparison; not new copper export',
                      'Current44 misplaced switches remain unresolved and invalidate actual assembled XY alignment',
                      'Catalogue nominal stroke is not a guaranteed switching or damage limit']}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'native-stack.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['keys','dimensions']}))
