"""Measure actual relieved window faces and test/restore a driving parameter."""
import hashlib
import csv
import json
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path(r'C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path(r'D:/popcalc-offload/phase27-guide-pin-relief')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();doc=m.app.activeDocument
    ex=json.loads((OUT/'exports.json').read_text())
    assert doc.dataFile.name=='pop!calc' and not doc.isModified and doc.dataFile.versionNumber==12
    assert m.d.userParameters.count==ex['parameters'] and m.d.timeline.count==ex['timeline']
    assert not m.errors(),m.errors()
    tmp=adsk.fusion.TemporaryBRepManager.get();before={}
    for o in m.physical():
        before[o.fullPathName]=[tmp.copy(b.createForAssemblyContext(o)) for b in o.component.bRepBodies]
    original={p.name:p.expression for p in m.d.userParameters}
    front=m.findp('Front_Shell');rear=m.findp('Rear_Shell');keeper_rows=[]
    def yfaces(o,y,x1,x2):
        out=[]
        for b in o.component.bRepBodies:
            for face in b.faces:
                proxy=face.createForAssemblyContext(o);bb=m.bbox(proxy)
                if abs(bb[1]-y)<1e-5 and abs(bb[4]-y)<1e-5 and abs(bb[0]-x1)<1e-5 and abs(bb[3]-x2)<1e-5:
                    out.append(proxy)
        assert out,(o.fullPathName,y,x1,x2)
        return out
    def distance(aa,bb):
        return min(m.app.measureManager.measureMinimumDistance(a,b).value*10 for a in aa for b in bb)
    for o in m.physical():
        if not o.component.name.startswith('P27_'):continue
        y=float(o.attributes.itemByName('Phase27','guide_keeper_y').value)
        right=o.attributes.itemByName('Phase27','guide_keeper_side').value=='RIGHT'
        pin_x=(90.5,91.5) if right else (3.5,4.5)
        window_x=(90.4,91.6) if right else (3.4,4.6)
        roof_x=(90.3,91.7) if right else (3.3,4.7)
        for sign in [-1,1]:
            pin=yfaces(rear,y+sign*.7,*pin_x)
            window=yfaces(o,y+sign*1.1,*window_x)
            roof=yfaces(front,y+sign*1.2,*roof_x)
            blade_gap=distance(pin,window);roof_gap=distance(pin,roof)
            assert abs(blade_gap-.4)<1e-5 and abs(roof_gap-.5)<1e-5,(blade_gap,roof_gap)
            keeper_rows.append({'path':o.fullPathName,'window_end_sign':sign,
                                'actual_pin_window_y_clearance_mm':blade_gap,'actual_pin_roof_y_clearance_mm':roof_gap})
        bb=m.bbox(o)
        assert abs(bb[4]-bb[1]-3.2)<1e-5
        assert abs(sum(b.volume*1000 for b in o.component.bRepBodies)-7.824)<1e-4
    p=m.d.userParameters.itemByName('guide_keeper_pin_y_clearance')
    try:
        p.expression='.45 mm'
        assert m.d.computeAll() and not m.errors(),m.errors()
        assert abs(m.n('guide_keeper_window_y')-2.3)<1e-5
        assert abs(m.n('guide_keeper_blade_y')-3.3)<1e-5
        assert abs(m.n('guide_keeper_support_y')-4.7)<1e-5
        for o in m.physical():
            if o.component.name.startswith('P27_'):
                bb=m.bbox(o);assert abs(bb[4]-bb[1]-3.3)<1e-5
                assert abs(sum(b.volume*1000 for b in o.component.bRepBodies)-8.046)<1e-4
    finally:
        p.expression=original['guide_keeper_pin_y_clearance']
    assert m.d.computeAll() and not m.errors(),m.errors()
    assert original=={p.name:p.expression for p in m.d.userParameters}
    for o in m.physical():
        prior=before[o.fullPathName]
        for a,b in zip(prior,o.component.bRepBodies):
            current=tmp.copy(b.createForAssemblyContext(o))
            for target,tool in [(a,current),(current,a)]:
                delta=tmp.copy(target)
                assert tmp.booleanOperation(delta,tool,adsk.fusion.BooleanTypes.DifferenceBooleanType)
                assert delta.faces.count==0,o.fullPathName
    battery=m.findp('Battery_6p5mm');hits=m.hits([battery,rear,m.findp('popcalc_PCB')])
    assert len(hits)==1 and abs(hits[0]['overlap_mm3']-1350)<.01,hits
    copper=json.loads(Path(r'D:/popcalc-offload/phase27-pcb-mechanical-datum/switch-copper-validation.json').read_text())
    assert hashlib.sha256((ROOT/'hardware/popcalc.kicad_pcb').read_bytes()).hexdigest()==copper['pcb_sha256']
    transform=m.findp('popcalc_PCB').transform2.asArray()
    assert abs(transform[3]*10+50.3)<1e-6 and abs(transform[7]*10+9.33)<1e-6
    reservations=[]
    half=m.n('guide_keeper_support_y')/2
    for y in [75,116,164]:
        for side,x1,x2 in [('LEFT',5,5.8),('RIGHT',89.2,90)]:
            reservations.append({'region':f'GUIDE_CHANNEL_{side}_Y{y}',
                'device_x_min_mm':x1,'device_x_max_mm':x2,
                'device_y_min_mm':y-half,'device_y_max_mm':y+half,
                'kicad_x_min_mm':x1+50.3,'kicad_x_max_mm':x2+50.3,
                'kicad_y_min_mm':y-half+9.33,'kicad_y_max_mm':y+half+9.33,
                'component_side':'F.Cu','gross_copper_to_channel_gap_mm':5.01-m.n('guide_keeper_roof_top'),
                'status':'PROPOSED mechanical height reservation; no copper keepout; owner controls all PCB placement'})
    with (OUT/'pcb-component-height-reservations.csv').open('w',newline='',encoding='utf8') as output:
        writer=csv.DictWriter(output,fieldnames=list(reservations[0]));writer.writeheader();writer.writerows(reservations)
    report={'result':'NATIVE FACE MEASUREMENTS AND PARAMETER RESTORE PASS',
            'version':12,'parameters':m.d.userParameters.count,'timeline':m.d.timeline.count,
            'source_native_sha256':ex['native_sha256'],'measured_window_ends':keeper_rows,
            'pcb_component_height_reservations':reservations,'pcb_sha256':copper['pcb_sha256'],
            'parameter_test':{'name':'guide_keeper_pin_y_clearance','from_mm':.4,'to_mm':.45,'restored_mm':.4,
                              'all_97_restored_solids_bidirectionally_equivalent':True},
            'battery_conflict_retained':hits,'physical_tested':False,
            'vertical_fits_and_switch_overtravel_qualified':False,'strength_or_process_qualified':False}
    source_file=doc.dataFile
    doc.close(False)
    restored=m.app.documents.open(source_file,True)
    assert restored and not restored.isModified and restored.dataFile.versionNumber==12
    report['saved_source_reopened_clean']=True
    (OUT/'dimensions.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='measured_window_ends'}))
