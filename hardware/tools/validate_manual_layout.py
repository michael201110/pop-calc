"""Read-only native KiCad/connection checks of the current manual-layout handoff.

Usage: python hardware/tools/validate_manual_layout.py --output D:/.../new-folder
An existing output folder is rejected to preserve prior validation evidence.
"""
from pathlib import Path
import argparse
import collections
import csv
import hashlib
import json
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
H=ROOT/'hardware'
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def native(out):
    import pcbnew as pcb
    plan=json.loads((out/'components.json').read_text(encoding='utf8'))
    b=pcb.LoadBoard(str(H/'popcalc.kicad_pcb'))
    before=pcb.LoadBoard(str(Path('D:/popcalc-offload/manual-layout-handoff-20261026/before/hardware/popcalc.kicad_pcb')))
    edges=lambda x:sorted((int(d.GetShape()),d.GetStart().x,d.GetStart().y,d.GetEnd().x,d.GetEnd().y,d.GetWidth())
                           for d in x.GetDrawings() if d.GetLayer()==pcb.Edge_Cuts)
    assert edges(b)==edges(before)
    fps={f.GetReference():f for f in b.GetFootprints()}
    assert len(fps)==len(list(b.GetFootprints()))==len(plan)==199
    assert set(fps)==set(plan)
    rows=[]
    for ref,c in sorted(plan.items()):
        assert c['footprint'],ref
        lib,name=c['footprint'].split(':',1)
        directory=H/'libraries/footprints/popcalc.pretty' if lib=='popcalc' else K.parent/'share/kicad/footprints'/(lib+'.pretty')
        land=pcb.FootprintLoad(str(directory),name);assert land,(ref,c['footprint'])
        numbers={p.GetNumber() for p in land.Pads()}
        assert set(c['pins'])<=numbers,(ref,'Symbol terminals missing from land')
        assert not numbers-set(c['pins'])-{''},(ref,'Unmapped numbered land')
        f=fps[ref]
        assert f.GetFPIDAsString()==c['footprint'] and f.GetValue()==c['value']
        assert f.GetLayer()==pcb.F_Cu
        for p in f.Pads():
            if p.GetNumber():assert p.GetNetname()==c['pins'][p.GetNumber()],(ref,p.GetNumber())
            else:assert p.GetNetCode()==0
        fixed=ref.startswith('SW') and ref[2:].isdigit() and 1<=int(ref[2:])<=49
        assert f.IsLocked()==fixed
        if not fixed:assert pcb.ToMM(f.GetPosition().x)>=210
        rows.append({'reference':ref,'footprint':c['footprint'],'numbered_terminal_coverage':'PASS',
                     'x_mm':pcb.ToMM(f.GetPosition().x),'y_mm':pcb.ToMM(f.GetPosition().y),
                     'rotation_deg':f.GetOrientationDegrees(),'locked':fixed,'layer':'F.Cu'})
    assert b.GetCopperLayerCount()==4 and abs(pcb.ToMM(b.GetDesignSettings().GetBoardThickness())-1.6)<1e-9
    assert not list(b.GetTracks()) and not list(b.Zones())
    # Explicit copper-feature checks, independent of schematic field strings.
    jp={p.GetNumber():p for p in fps['JP1'].Pads()}
    gap=abs(jp['1'].GetPosition().x-jp['2'].GetPosition().x)-(jp['1'].GetSize().x+jp['2'].GetSize().x)/2
    assert abs(pcb.ToMM(gap)-.3)<1e-6 and jp['1'].GetNetname()!=jp['2'].GetNetname()
    assert all(not p.IsOnLayer(pcb.F_Paste) for p in jp.values())
    led={p.GetNumber():p for p in fps['D50'].Pads()}
    assert led['1'].GetNetname()=='GND'
    assert all(p.GetSize()==pcb.VECTOR2I(pcb.FromMM(.8),pcb.FromMM(.8)) for p in led.values())
    assert abs(abs(pcb.ToMM(led['1'].GetPosition().x-led['2'].GetPosition().x))-1.65)<1e-6
    j2={p.GetNumber():p for p in fps['J2'].Pads() if p.GetNumber()}
    assert set(j2)=={'1','2','3'}
    assert all(p.GetSize()==pcb.VECTOR2I(pcb.FromMM(.9),pcb.FromMM(.6)) for p in j2.values())
    assert abs(abs(pcb.ToMM(j2['1'].GetPosition().y-j2['3'].GetPosition().y))-2.6)<1e-6
    with (out/'footprint-pin-placement.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    (out/'native.json').write_text(json.dumps(dict(kicad=pcb.GetBuildVersion(),footprints=199,
        assigned_and_loadable=199,missing_footprints=[],all_numbered_pads_mapped=True,
        all_F_Cu=True,fixed_keys=49,staged_unlocked=150,outline_preserved=True,
        layers=4,thickness_mm=1.6,tracks=0,vias=0,copper_zones=0,
        charge_enable_gap_mm=pcb.ToMM(gap),charge_enable_no_paste=True,
        charging_hardware_disabled_as_drawn=True,physical_verified=False),indent=2)+'\n')


def main(out):
    import sexpdata as sx
    assert not out.exists(),'Use a new validation directory to preserve evidence'
    out.mkdir(parents=True)
    sources=[*H.glob('*.kicad_*'),H/'fp-lib-table',H/'sym-lib-table',
             *sorted((H/'schematics').glob('*.kicad_sch')),
             *[p for p in (H/'libraries').rglob('*') if p.is_file()]]
    sources=[p for p in sources if p.is_file()]
    hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sources}
    commands=[]
    def run(label,args):
        args=list(map(str,args));p=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
        (out/(label+'.log')).write_text(p.stdout+p.stderr,encoding='utf8')
        commands.append({'label':label,'command':args,'exit_code':p.returncode})
        (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        assert p.returncode==0,(label,p.stderr)
    cli=K/'kicad-cli.exe'
    run('netlist',[cli,'sch','export','netlist','-o',out/'current.net',H/'popcalc.kicad_sch'])
    tag=lambda n:str(n[0]) if isinstance(n,list) and n else ''
    one=lambda n,k:next(v for v in n if tag(v)==k)
    tree=sx.loads((out/'current.net').read_text(encoding='utf8'));components={}
    for c in one(tree,'components')[1:]:
        components[one(c,'ref')[1]]=dict(value=one(c,'value')[1],footprint=one(c,'footprint')[1],pins={})
    for net in one(tree,'nets')[1:]:
        for n in net:
            if tag(n)=='node':components[one(n,'ref')[1]]['pins'][str(one(n,'pin')[1])]=one(net,'name')[1]
    assert len(components)==199 and all(c['footprint'] for c in components.values())
    (out/'components.json').write_text(json.dumps(components,indent=2)+'\n')
    baseline=sx.loads(Path('D:/popcalc-offload/manual-layout-handoff-20261026/production.net').read_text(encoding='utf8'))
    old={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1] for net in one(baseline,'nets')[1:] for n in net if tag(n)=='node'}
    current={(r,p):net for r,c in components.items() for p,net in c['pins'].items()}
    assert set(current)-set(old)=={('R60','1'),('R60','2'),('SW53','3')}
    assert all(old[k]==current[k] for k in old if k not in [('SW50','1'),('SW53','1'),('SW53','2')])
    assert current['R60','1']==old['SW50','1']==current['C8','1']
    assert current['R60','2']==current['SW50','1']
    assert current['SW53','1']=='GND' and current['SW53','2']==old['SW53','1']
    assert current['JP1','1']!=current['JP1','2']
    run('native',[K/'python.exe',Path(__file__),'--native','--output',out])
    run('erc-default',[cli,'sch','erc','--format','json','-o',out/'erc-default.json',H/'popcalc.kicad_sch'])
    expanded=out/'expanded';expanded.mkdir()
    for p in [H/'popcalc.kicad_sch',H/'popcalc.kicad_pro',*sorted((H/'schematics').glob('*.kicad_sch'))]:
        dest=expanded/p.relative_to(H);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    for name in ['sym-lib-table','fp-lib-table']:
        (expanded/name).write_text((H/name).read_text(encoding='utf8').replace('${KIPRJMOD}',H.as_posix()),encoding='utf8')
    project=json.loads((expanded/'popcalc.kicad_pro').read_text(encoding='utf8'))
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:
        project['erc']['rule_severities'][key]='warning'
    (expanded/'popcalc.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
    run('erc-expanded',[cli,'sch','erc','--format','json','-o',out/'erc-expanded.json',expanded/'popcalc.kicad_sch'])
    run('drc',[cli,'pcb','drc','--format','json','--schematic-parity','-o',out/'drc.json',H/'popcalc.kicad_pcb'])
    erc={}
    for mode in ['default','expanded']:
        j=json.loads((out/('erc-'+mode+'.json')).read_text(encoding='utf8'));v=[v for s in j['sheets'] for v in s['violations']]
        erc[mode]={'errors':sum(x['severity']=='error' for x in v),'warnings':sum(x['severity']=='warning' for x in v),
                   'types':dict(collections.Counter(x['type'] for x in v))}
        assert erc[mode]['errors']==0
    d=json.loads((out/'drc.json').read_text(encoding='utf8'));assert not d['schematic_parity']
    assert {x['type'] for x in d['violations']}=={'hole_clearance','clearance'}
    assert len(d['violations'])==6
    for p,h in hashes.items():assert sha(ROOT/p)==h,'Source changed during read-only validation: '+p
    result={'status':'ALL DRAWN PARTS ASSIGNED / PCB PARITY PASS; ELECTRICAL CLOSURE STILL PARTIAL',
            'components':199,'missing_footprints':0,'pin_memberships':len(current),'nets':len(one(tree,'nets'))-1,
            'ERC':erc,'DRC':{'manufacturing_violations':6,'types':dict(collections.Counter(x['type'] for x in d['violations'])),
                            'unconnected_items':len(d['unconnected_items']),'schematic_parity':0},
            'source_hashes':hashes,'source_unchanged_by_validation':True,'physical_tested':False}
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='source_hashes'},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
    native(a.output) if a.native else main(a.output)
