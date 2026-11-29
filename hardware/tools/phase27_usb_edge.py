"""Read-only native footprint edge-support screen for three USB positions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=Path('D:/popcalc-offload/phase27-quilter-sync')
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def native():
    import pcbnew as pcb
    review=OUT/'popcalc-source-reconciled-INCOMPLETE-REVIEW.kicad_pcb'
    assert sha(review)=='e86e64b42f992e279a66e7867267e6c5e152f2e27feb07cd484502d77c1c50d5'
    board=pcb.LoadBoard(str(review))
    edges=[g for g in board.GetDrawings() if g.GetLayer()==pcb.Edge_Cuts]
    assert len(edges)==4 and all(g.GetShape()==pcb.SHAPE_T_SEGMENT for g in edges)
    points=[g.GetStart() for g in edges]+[g.GetEnd() for g in edges]
    xmin,xmax=min(p.x for p in points),max(p.x for p in points)
    ymin,ymax=min(p.y for p in points),max(p.y for p in points)
    assert [pcb.ToMM(v) for v in [xmin,ymin,xmax,ymax]]==[55.3,23.33,140.3,186.83]
    assert all(g.GetStart().x==g.GetEnd().x or g.GetStart().y==g.GetEnd().y for g in edges)
    lib=K.parent/'share/kicad/footprints/Connector_USB.pretty'
    name='USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'
    land=lib/(name+'.kicad_mod')
    assert sha(land)=='012da5bac71f8e9d4f59d0f7041c3cd8e1e5af3a3d297354b974f61ab24e8691'
    cases=[]
    for label,anchor in [('OFF_CENTRE_CURRENT',(124.8,183.155)),
                         ('CENTRED_SAME_DEPTH',(97.8,183.155)),
                         ('CENTRED_OUTWARD_1p4',(97.8,184.555))]:
        scratch=pcb.BOARD()
        f=pcb.FootprintLoad(str(lib),name);scratch.Add(f)
        pos=pcb.VECTOR2I(*[pcb.FromMM(x) for x in anchor])
        f.SetPosition(pos);f.Flip(pos,True);f.SetOrientationDegrees(180)
        pads=[]
        for p in f.Pads():
            bb=p.GetBoundingBox()
            clearance=pcb.ToMM(min(bb.GetLeft()-xmin,xmax-bb.GetRight(),bb.GetTop()-ymin,ymax-bb.GetBottom()))
            drill=p.GetDrillSize();at=p.GetPosition()
            # All holes/slots remain parallel to board axes after a180deg flip.
            hole_margin=pcb.ToMM(min(at.x-drill.x//2-xmin,xmax-at.x-drill.x//2,
                                     at.y-drill.y//2-ymin,ymax-at.y-drill.y//2)) if drill.x else None
            pads.append(dict(number=p.GetNumber(),type=p.GetAttribute(),
                centre_board_mm=[pcb.ToMM(at.x),pcb.ToMM(at.y)],
                copper_or_npth_bbox_margin_mm=clearance,drill_edge_margin_mm=hole_margin))
        numbered=[p for p in pads if p['number']]
        holes=[p for p in pads if p['drill_edge_margin_mm'] is not None]
        assert len(pads)==22 and len(numbered)==20 and len(holes)==6
        cases.append(dict(case=label,anchor_board_mm=anchor,side='B.Cu',angle_deg=180,
            body_overhang_beyond_board_mm=anchor[1]+3.675-pcb.ToMM(ymax),
            conservative_min_numbered_pad_bbox_to_outline_mm=min(p['copper_or_npth_bbox_margin_mm'] for p in numbered),
            min_drill_edge_to_outline_mm=min(p['drill_edge_margin_mm'] for p in holes),pads=pads))
    assert abs(cases[2]['conservative_min_numbered_pad_bbox_to_outline_mm']-.3)<1e-6
    assert abs(cases[2]['min_drill_edge_to_outline_mm']-.5)<1e-6
    assert sha(review)=='e86e64b42f992e279a66e7867267e6c5e152f2e27feb07cd484502d77c1c50d5'
    report=dict(status='NOMINAL EDGE SUPPORT SCREEN ONLY; NO PLACEMENT APPLIED',
        source_review_sha256=sha(review),footprint_sha256=sha(land),
        mechanical_trial_sha256=sha(OUT/'centered-usb-native.json'),trials=cases,
        not_verified=['Manufacturer approval for body overhang beyond recommended PCB-edge datum.',
                      'Finished board-edge/slot/drill/copper registration tolerances and structural support.',
                      '1.6mm board with0.95mm nominal shell stakes: solder process and retention strength.',
                      'Exact plug geometry, shell opening, solder mask/stencil, all unrelated component clearances.',
                      'Existing internal J1 hole-to-copper violations remain unchanged.'],
        board_saved=False,exception_applied=False,physical_tested=False)
    (OUT/'usb-edge-screen.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps({**{k:v for k,v in report.items() if k!='trials'},'trials':[{k:v for k,v in t.items() if k!='pads'} for t in cases]}))


def main():
    protected=json.loads((OUT/'input-plan.json').read_text())['protected_sources']
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    r=subprocess.run([str(K/'python.exe'),str(Path(__file__)),'--native'],capture_output=True,text=True,encoding='utf8')
    (OUT/'usb-edge-command.json').write_text(json.dumps(dict(returncode=r.returncode,output=r.stdout+r.stderr),indent=2),encoding='utf8')
    assert r.returncode==0,r.stdout+r.stderr
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    print(r.stdout)


if __name__=='__main__':
    if '--native' in sys.argv:native()
    else:main()
