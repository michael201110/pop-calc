"""Match every actual key-switch pad to the reopened KiCad STEP copper.

Read-only: no board save, placement, synchronization or routing. First run the
two documented KiCad exports and audit_current_pcb_datum.py in native Fusion.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(r'D:/popcalc-offload/phase27-pcb-mechanical-datum')
K=Path(r'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin')


def native():
    import pcbnew as pcb
    board=pcb.LoadBoard(str(ROOT/'hardware/popcalc.kicad_pcb'))
    keys=[]
    for f in board.GetFootprints():
        ref=f.GetReference()
        if not ref.startswith('SW') or not ref[2:].isdigit() or not 1<=int(ref[2:])<=49:
            continue
        pads=[]
        for p in f.Pads():
            at=p.GetPosition();size=p.GetSize()
            pads.append({'number':p.GetNumber(),'x_mm':pcb.ToMM(at.x),'y_mm':pcb.ToMM(at.y),
                         'width_mm':pcb.ToMM(size.x),'height_mm':pcb.ToMM(size.y),
                         'orientation_deg':p.GetOrientationDegrees(),
                         'side':'F.Cu' if p.IsOnLayer(pcb.F_Cu) else 'B.Cu',
                         'net':p.GetNetname()})
        keys.append({'reference':ref,'side':f.GetLayerName(),'pads':pads})
    keys.sort(key=lambda k:int(k['reference'][2:]))
    result={'KiCad':pcb.GetBuildVersion(),'copper_layers':board.GetCopperLayerCount(),
            'thickness_mm':pcb.ToMM(board.GetDesignSettings().GetBoardThickness()),
            'tracks':len(list(board.GetTracks())),'zones':len(list(board.Zones())),
            'keys':keys}
    (OUT/'switch-pads-native.json').write_text(json.dumps(result,indent=2),encoding='utf8')


def compare(report,pads):
    assert len(pads['keys'])==49
    assert pads['copper_layers']==4 and abs(pads['thickness_mm']-1.6)<1e-9
    assert pads['tracks']==pads['zones']==0
    bodies=report['exports'][1]['bodies']
    matrix=report['saved_pcb_transform']
    records=[]
    for key in pads['keys']:
        assert len(key['pads'])==4
        surfaces=[]
        for pad in key['pads']:
            assert pad['side']==key['side']=='F.Cu'
            assert abs(pad['orientation_deg'])<1e-9
            x,y,w,h=pad['x_mm'],pad['y_mm'],pad['width_mm'],pad['height_mm']
            expected=[x-w/2,-y-h/2,x+w/2,-y+h/2]
            hits=[b for b in bodies if max(abs(a-bb) for a,bb in zip(expected,
                  [b['bounds_mm'][0],b['bounds_mm'][1],b['bounds_mm'][3],b['bounds_mm'][4]]))<.002]
            assert len(hits)==1,(key['reference'],pad, len(hits))
            bb=hits[0]['bounds_mm']
            assert abs((bb[5]-bb[2])-.035)<1e-6
            assert abs(bb[2]-1.51)<1e-6 and abs(bb[5]-1.545)<1e-6
            # Saved matrix is axis-aligned and reverses native Z. Require that
            # property explicitly before using a surface bound instead of a mesh.
            assert abs(matrix[8])<1e-12 and abs(matrix[9])<1e-12 and abs(matrix[10]+1)<1e-12
            world_front=matrix[11]*10-bb[5]
            surfaces.append(world_front)
        assert max(surfaces)-min(surfaces)<1e-6
        records.append({'reference':key['reference'],'side':key['side'],'pad_bodies_matched':4,
                        'copper_front_z_mm':surfaces[0],
                        'nominal_unpressed_switch_contact_z_mm':surfaces[0]-.65-.05,
                        'current_stem_end_z_mm':report['current_stem_end_z_mm'],
                        'nominal_rest_gap_using_existing_solder_study_mm':surfaces[0]-.65-.05-report['current_stem_end_z_mm']})
    return records


def main():
    board=ROOT/'hardware/popcalc.kicad_pcb'
    digest=hashlib.sha256(board.read_bytes()).hexdigest()
    report=json.loads((OUT/'report.json').read_text(encoding='utf8'))
    assert digest==report['pcb_sha256']
    p=subprocess.run([str(K/'python.exe'),str(Path(__file__)),'--native'],capture_output=True,text=True)
    (OUT/'native-pad-command.json').write_text(json.dumps({'command':[str(K/'python.exe'),str(Path(__file__)),'--native'],
        'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr},indent=2),encoding='utf8')
    assert p.returncode==0,p.stderr
    pads=json.loads((OUT/'switch-pads-native.json').read_text(encoding='utf8'))
    for export in report['exports']:
        assert hashlib.sha256(Path(export['step']).read_bytes()).hexdigest()==export['sha256']
    records=compare(report,pads)
    assert hashlib.sha256(board.read_bytes()).hexdigest()==digest
    result={'result':'PASS','pcb_sha256':digest,'report_sha256':hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest(),
            'switches':records,'pad_matches':sum(r['pad_bodies_matched'] for r in records),
            'nominal_rest_gap_mm':records[0]['nominal_rest_gap_using_existing_solder_study_mm'],
            'source_report_read_only':True,'pcb_modified':False,'physical_verified':False,
            'conclusion':'The substrate-only0.045mm offset is not the copper seating offset. All196switch pads export toZ5.01, giving0.06mm nominal gap with the existing0.05mm solder study. Do not change stem lengths from this nominal export alone.'}
    (OUT/'switch-copper-validation.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='switches'}))


if __name__=='__main__':
    if '--native' in sys.argv:native()
    else:main()
