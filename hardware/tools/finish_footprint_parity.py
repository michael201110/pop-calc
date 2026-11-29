"""Correct exact local-footprint filters and copper-feature BOM semantics.

No ERC category or PCB clearance rule is disabled or weakened.
"""
from pathlib import Path
import json
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]
OUT=Path('D:/popcalc-offload/schematic-footprint-closure-20261026/parity')
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'
tag=lambda n:str(n[0]) if isinstance(n,list) and n else ''
one=lambda n,k:next(v for v in n if tag(v)==k)
TARGETS={'power':{'J2','J3','JP1'},'debug':{'J4'}}
ACCEPTED={
 'Connector_Generic:Conn_01x03':['popcalc:JST_ADH_BM03B_ADHSS_GAN_ETB','popcalc:JST_ACH_BM03B_3P_MechanicalPads'],
 'Connector_Generic:Conn_01x02':['popcalc:JST_ACH_BM02B_2P_MechanicalPads'],
 'Jumper:Jumper_2_Open':['Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm'],
}


def main():
    import sexpdata as sx
    assert not (OUT/'changes.json').exists(),'One-shot already applied; inspect receipt'
    assert not (OUT/'before').exists(),'An earlier attempt has recovery files; use --verify'
    OUT.mkdir(parents=True,exist_ok=True)
    changes=[]
    for sheet,refs in TARGETS.items():
        p=ROOT/'hardware/schematics'/(sheet+'.kicad_sch')
        dest=OUT/'before'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
        tree=sx.loads(p.read_text(encoding='utf8'))
        libs={n[1]:n for n in one(tree,'lib_symbols') if tag(n)=='symbol'}
        for n in tree:
            if tag(n)!='symbol':continue
            props={v[1]:v for v in n if tag(v)=='property'}
            ref=props['Reference'][2]
            if ref not in refs:continue
            lib=libs[one(n,'lib_id')[1]]
            filt=next(v for v in lib if tag(v)=='property' and v[1]=='ki_fp_filters')
            land=props['Footprint'][2]
            for candidate in ACCEPTED[one(n,'lib_id')[1]]:
                if candidate not in filt[2].split():filt[2]+=' '+candidate
            changes.append({'reference':ref,'exact_compatible_filter_added':land})
            if ref=='JP1':
                assert one(n,'in_bom')[1]==sx.Symbol('yes')
                one(n,'in_bom')[1]=sx.Symbol('no')
                changes[-1]['in_bom']='no: bare copper feature, never a fitted charge-enable part'
        p.write_text(sx.dumps(tree)+'\n',encoding='utf8')
    board=ROOT/'hardware/popcalc.kicad_pcb'
    shutil.copy2(board,OUT/'board-before.kicad_pcb')
    command=[str(K/'python.exe'),str(Path(__file__)),'--native']
    result=subprocess.run(command,capture_output=True,text=True,encoding='utf8')
    (OUT/'native.log').write_text(result.stdout+result.stderr)
    assert result.returncode==0,result.stderr
    (OUT/'changes.json').write_text(json.dumps(changes,indent=2)+'\n')
    print(json.dumps(changes,indent=2))


def verify():
    import sexpdata as sx
    from copy import deepcopy
    changes=[]
    for sheet,refs in TARGETS.items():
        p=ROOT/'hardware/schematics'/(sheet+'.kicad_sch')
        before=sx.loads((OUT/'before'/p.relative_to(ROOT)).read_text(encoding='utf8'))
        expected=deepcopy(before);actual=sx.loads(p.read_text(encoding='utf8'))
        libs={n[1]:n for n in one(expected,'lib_symbols') if tag(n)=='symbol'}
        actual_libs={n[1]:n for n in one(actual,'lib_symbols') if tag(n)=='symbol'}
        for n in expected:
            if tag(n)!='symbol':continue
            props={v[1]:v for v in n if tag(v)=='property'};ref=props['Reference'][2]
            if ref not in refs:continue
            ident=one(n,'lib_id')[1]
            filt=next(v for v in libs[ident] if tag(v)=='property' and v[1]=='ki_fp_filters')
            filt[2]+=' '+' '.join(ACCEPTED[ident])
            current=next(v for v in actual_libs[ident] if tag(v)=='property' and v[1]=='ki_fp_filters')
            assert set(current[2].split())<=set(filt[2].split())
            current[2]=filt[2]
            if ref=='JP1':one(n,'in_bom')[1]=sx.Symbol('no')
            changes.append({'reference':ref,'compatible_filters':filt[2]})
        assert expected==actual,'Unexpected source delta outside exact filters/BOM flag'
        p.write_text(sx.dumps(expected)+'\n',encoding='utf8')
    assert (OUT/'silkscreen.json').exists()
    (OUT/'changes.json').write_text(json.dumps(changes,indent=2)+'\n')
    print(json.dumps(changes,indent=2))


def native():
    import pcbnew as pcb
    p=ROOT/'hardware/popcalc.kicad_pcb';b=pcb.LoadBoard(str(p))
    before={f.GetReference():(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),f.IsLocked()) for f in b.GetFootprints()}
    changed=[]
    for f in b.GetFootprints():
        if f.GetReference() not in ['SW50','SW51','SW52']:continue
        text=f.Reference();size=text.GetTextSize()
        assert abs(pcb.ToMM(size.x)-.7)<1e-6 and abs(pcb.ToMM(size.y)-.7)<1e-6
        text.SetTextSize(pcb.VECTOR2I(pcb.FromMM(.8),pcb.FromMM(.8)));changed.append(f.GetReference())
    assert len(changed)==3
    assert pcb.SaveBoard(str(p),b)
    fresh=pcb.LoadBoard(str(p))
    after={f.GetReference():(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),f.IsLocked()) for f in fresh.GetFootprints()}
    assert before==after and not list(fresh.GetTracks()) and not list(fresh.Zones())
    (OUT/'silkscreen.json').write_text(json.dumps({'references':changed,'height_mm':.8,'placement_preserved':True,'rules_unchanged':True},indent=2)+'\n')


if __name__=='__main__':
    import sys
    native() if '--native' in sys.argv else verify() if '--verify' in sys.argv else main()
