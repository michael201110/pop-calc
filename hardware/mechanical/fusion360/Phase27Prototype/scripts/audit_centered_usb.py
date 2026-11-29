"""Transient native-solid USB packaging trials; no saved model is changed."""
import hashlib
import json
import math
import sys
from pathlib import Path
import adsk.core
import adsk.fusion

ROOT=Path('C:/Users/michael/Documents/GitHub/popcalc')
OUT=Path('D:/popcalc-offload/phase27-quilter-sync')
sys.path.insert(0,str(ROOT/'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power


def run(_context: str):
    m=Power();doc=m.app.activeDocument
    assert doc.dataFile.versionNumber==12 and not doc.isModified
    assert m.d.userParameters.count==217 and m.d.timeline.count==1706
    params={p.name:p.expression for p in m.d.userParameters}
    board=ROOT/'hardware/popcalc.kicad_pcb'
    board_hash=hashlib.sha256(board.read_bytes()).hexdigest()
    tmp=adsk.fusion.TemporaryBRepManager.get()
    def bb(body):
        b=body.preciseBoundingBox
        return [b.minPoint.x*10,b.minPoint.y*10,b.minPoint.z*10,
                b.maxPoint.x*10,b.maxPoint.y*10,b.maxPoint.z*10]
    def inventory():
        out=[]
        for o in m.physical():
            if o.component.name.startswith('Editable_Legends'):continue
            for b in o.component.bRepBodies:
                proxy=b.createForAssemblyContext(o)
                out.append((o.fullPathName,b.name,bb(proxy),proxy.volume*1000))
        return out
    before=inventory()
    rows=[]
    for o in m.physical():
        if o.component.name.startswith('Editable_Legends'):continue
        for b in o.component.bRepBodies:
            proxy=b.createForAssemblyContext(o)
            rows.append(dict(path=o.fullPathName,body=b.name,solid=tmp.copy(proxy),bounds=bb(proxy)))
    assert len(rows)==103,len(rows)
    usb=[o for o in m.root.allOccurrences if o.component.name=='USB_C_MATING_AND_CABLE_RESERVE']
    assert len(usb)==1
    guests={b.name:tmp.copy(b.createForAssemblyContext(usb[0])) for b in usb[0].component.bRepBodies}
    assert set(guests)=={'Body5','Body6'}
    expected={'Body5':[70.03,170.15,6.6,78.97,177.5,9.91],
              'Body6':[68.335,174,6.48,80.665,194,10.18]}
    for name,body in guests.items():assert max(abs(a-b) for a,b in zip(bb(body),expected[name]))<1e-6
    cases=[]
    for label,dx,dy in [('CURRENT_OFF_CENTRE',0,0),('CENTRED_UNCHANGED_BATTERY',-27,0),
                        ('CENTRED_OUTWARD_1p4_REQUIRES_NEW_OPENING_AND_BOARD_EDGE_REVIEW',-27,1.4)]:
        checks=[]
        for name,guest in guests.items():
            moved=tmp.copy(guest)
            mat=adsk.core.Matrix3D.create()
            mat.translation=adsk.core.Vector3D.create(dx/10,dy/10,0)
            assert tmp.transform(moved,mat)
            for row in rows:
                a,b=bb(moved),row['bounds']
                lower=math.sqrt(sum(max(0,a[i]-b[i+3],b[i]-a[i+3])**2 for i in range(3)))
                overlap=0
                if lower<1e-8:
                    intersection=tmp.copy(moved)
                    assert tmp.booleanOperation(intersection,row['solid'],adsk.fusion.BooleanTypes.IntersectionBooleanType)
                    if intersection.faces.count:overlap=intersection.volume*1000
                distance=m.app.measureManager.measureMinimumDistance(moved,row['solid']).value*10
                checks.append(dict(guest=name,path=row['path'],body=row['body'],overlap_mm3=overlap,distance_mm=distance))
        cases.append(dict(case=label,x_shift_mm=dx,y_shift_mm=dy,
            collisions=[r for r in checks if r['overlap_mm3']>1e-7],
            nearest_nonintersecting=sorted([r for r in checks if r['overlap_mm3']<=1e-7],key=lambda r:r['distance_mm'])[:8],
            all_pairs=checks))
    assert before==inventory() and params=={p.name:p.expression for p in m.d.userParameters}
    assert not doc.isModified and hashlib.sha256(board.read_bytes()).hexdigest()==board_hash
    assert sum(len(t['all_pairs']) for t in cases)==618
    # Explicitly reject a falsely clean centred result or a hidden current-plug conflict.
    assert any(r['guest']=='Body5' and 'Battery_SIDE_RETENTION' in r['path'] for r in cases[1]['collisions'])
    assert not any(r['guest']=='Body5' and 'Battery_' in r['path'] for r in cases[2]['collisions'])
    assert any(r['guest']=='Body6' and 'popcalc_PCB:' in r['path'] for r in cases[0]['collisions'])
    report=dict(document=doc.name,version=12,scope_physical_bodies=103,guest_envelopes=expected,
                trials=cases,pcb_sha256=board_hash,source_geometry_and_parameters_unchanged=True,
                physical_tested=False,port_position_approved=False,
                limits=['Guests are rectangular USB body/plug reservations, not manufacturer-exact solids.',
                        'Centred trial does not cut a new shell opening: shell overlaps identify required redesign, not an impossible port.',
                        'Solder lands, through-hole stakes/locator pegs, cable variability and unmodeled electronics are not included.',
                        'Battery envelope is unqualified; no battery compression or retention change is assumed.',
                        'Nominal solid distance is not a guaranteed manufacturing clearance.'])
    (OUT/'centered-usb-native.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({**{k:v for k,v in report.items() if k!='trials'},'trials':[{k:v for k,v in t.items() if k!='all_pairs'} for t in cases]}))
