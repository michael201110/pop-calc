"""Native, in-memory J1 datum proposal; does not save or place any PCB part."""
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
    evidence=json.loads((OUT/'usb-fusion-interface.json').read_text())
    assert evidence['version']==12 and not evidence['modified']
    matrix=evidence['pcb_transform']
    assert matrix==[1.,0.,0.,-5.03,0.,-1.,-1.2246467991473532e-16,-.933,0.,1.2246467991473532e-16,-1.,.6555,0.,0.,0.,1.]
    body=next(b['bounds_mm'] for b in evidence['usb_bodies'] if b['name']=='Body5')
    assert body==[70.03,170.15,6.6000000000000005,78.97,177.5,9.91]
    lib=K.parent/'share/kicad/footprints/Connector_USB.pretty'
    name='USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'
    source=lib/(name+'.kicad_mod')
    assert sha(source)=='012da5bac71f8e9d4f59d0f7041c3cd8e1e5af3a3d297354b974f61ab24e8691'
    review=OUT/'popcalc-source-reconciled-INCOMPLETE-REVIEW.kicad_pcb'
    assert sha(review)=='e86e64b42f992e279a66e7867267e6c5e152f2e27feb07cd484502d77c1c50d5'
    reference_board=pcb.LoadBoard(str(review))
    source_j1=[f for f in reference_board.GetFootprints() if f.GetReference()=='J1']
    assert len(source_j1)==1
    nets={p.GetNumber():p.GetNetname() for p in source_j1[0].Pads() if p.GetNumber()}
    assert len(nets)==17
    assert all(nets[n]=='GND' for n in ['A1','B12','A12','B1','SH'])
    edges=[g for g in reference_board.GetDrawings() if g.GetLayer()==pcb.Edge_Cuts]
    assert len(edges)==4
    assert abs(max(pcb.ToMM(g.GetEnd().y) for g in edges)-186.83)<1e-6
    # Convert board XY to the current saved assembly using the measured transform.
    # KiCad STEP maps board Y to -Y before the saved assembly flips it back.
    def world(point):return [pcb.ToMM(point.x)-50.3,pcb.ToMM(point.y)-9.33]
    anchor=[(body[0]+body[3])/2+50.3,(body[1]+body[4])/2+9.33]
    candidates=[]
    for side in ['F.Cu','B.Cu']:
        for angle in [0,180]:
            scratch=pcb.BOARD()
            f=pcb.FootprintLoad(str(lib),name)
            scratch.Add(f)
            pos=pcb.VECTOR2I(pcb.FromMM(anchor[0]),pcb.FromMM(anchor[1]))
            f.SetPosition(pos)
            if side=='B.Cu':f.Flip(pos,True)
            f.SetOrientationDegrees(angle)
            fab=[g for g in f.GraphicalItems() if isinstance(g,pcb.PCB_SHAPE) and g.GetLayerName() in ['F.Fab','B.Fab'] and g.GetShape()==pcb.SHAPE_T_RECT]
            edge=[g for g in f.GraphicalItems() if isinstance(g,pcb.PCB_SHAPE) and g.GetLayer()==pcb.Dwgs_User]
            assert len(fab)==len(edge)==1
            p,q=world(fab[0].GetStart()),world(fab[0].GetEnd())
            bounds=[min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1])]
            e0,e1=world(edge[0].GetStart()),world(edge[0].GetEnd())
            pads={p.GetNumber():world(p.GetPosition()) for p in f.Pads() if p.GetNumber() and p.GetNumber()!='SH'}
            candidates.append(dict(side=f.GetLayerName(),angle_deg=f.GetOrientationDegrees(),
                anchor_board_mm=[pcb.ToMM(f.GetPosition().x),pcb.ToMM(f.GetPosition().y)],
                body_world_xy_mm=bounds,marked_edge_world_mm=[e0,e1],pad_world_xy_mm=pads,
                terminal_nets=nets,
                edge_faces_bottom=all(abs(e[1]-177.5)<1e-6 for e in [e0,e1]),
                mounts_toward_rear=side=='B.Cu'))
    matches=[c for c in candidates if c['edge_faces_bottom'] and c['mounts_toward_rear']]
    assert len(matches)==1,matches
    chosen=matches[0]
    assert chosen['side']=='B.Cu' and chosen['angle_deg']==180
    assert max(abs(a-b) for a,b in zip(chosen['body_world_xy_mm'],[70.03,170.15,78.97,177.5]))<1e-6
    assert abs(anchor[0]-124.8)<1e-9 and abs(anchor[1]-183.155)<1e-9
    result=dict(status='REVIEW-ONLY NATIVE FOOTPRINT DATUM; NOT APPLIED',
        fusion_evidence_sha256=sha(OUT/'usb-fusion-interface.json'),footprint_sha256=sha(source),
        review_sha256=sha(review),
        candidates=candidates,selected_geometric_candidate=chosen,
        nominal_mounting_plane_z_mm=6.6,imported_substrate_back_z_mm=evidence['pcb_bounds_mm'][5],
        nominal_to_imported_mounting_difference_mm=6.6-evidence['pcb_bounds_mm'][5],
        critical_datum='Actual footprint edge line is localY=3.675mm. PCB Edge label text atY=3.1mm is not the datum.',
        PCB_saved=False,production_placement_approved=False,physical_tested=False,
        limits=['Bounding body match does not verify exact shell/stakes/locator holes or plug seating.',
                'B.Cu mirrors terminal positions; use native flip, never manually swap numbered nets.',
                'Finished stackup thickness/registration, solder height, shell support and J1 hole-clearance gate remain open.',
                'No floorplan clearance for other components is implied.'])
    (OUT/'usb-pcb-interface.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result))


def main():
    protected=json.loads((OUT/'input-plan.json').read_text())['protected_sources']
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    result=subprocess.run([str(K/'python.exe'),str(Path(__file__)),'--native'],capture_output=True,text=True,encoding='utf8')
    (OUT/'usb-pcb-interface-command.json').write_text(json.dumps(dict(returncode=result.returncode,output=result.stdout+result.stderr),indent=2),encoding='utf8')
    assert result.returncode==0,result.stdout+result.stderr
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    print(result.stdout)


if __name__=='__main__':
    if '--native' in sys.argv:native()
    else:main()
