"""Reconcile assigned schematic footprints/nets in an isolated Quilter review.

Never modify canonical PCB/schematics. New parts are staged OUTSIDE the outline,
not given a production placement. Nine unassigned footprints remain blockers.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
BASE=Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit')
OUT=Path('D:/popcalc-offload/phase27-quilter-sync')
INPUT=Path('D:/popcalc-offload/phase27-quilter-review/popcalc-keyboard-aligned-REVIEW.kicad_pcb')
TARGET=OUT/'popcalc-source-reconciled-INCOMPLETE-REVIEW.kicad_pcb'
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'
FLASH_SERIES='--flash-series' in sys.argv
if FLASH_SERIES:
    BASE=Path('D:/popcalc-offload/phase27-flash-series/electrical-audit')
    OUT=Path('D:/popcalc-offload/phase27-quilter-sync-flash-series')
    TARGET=OUT/'popcalc-source-reconciled-INCOMPLETE-REVIEW.kicad_pcb'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def native(create=False):
    import pcbnew as pcb
    plan=json.loads((OUT/'input-plan.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in plan['protected_sources'].items())
    assert sha(INPUT)==plan['aligned_input_sha256']
    source=pcb.LoadBoard(str(INPUT))
    desired=plan['components']
    assigned={ref:r for ref,r in desired.items() if r['footprint']}
    missing=sorted(set(desired)-set(assigned))
    assert len(assigned)==189 and len(missing)==9

    def geometry(fp):
        pads=[]
        for pad in fp.Pads():
            pos=pad.GetPosition();size=pad.GetSize();drill=pad.GetDrillSize()
            pads.append((pad.GetNumber(),pos.x,pos.y,size.x,size.y,drill.x,drill.y,
                         pad.GetShape(),pad.GetOrientationDegrees(),pad.GetLayerSet().FmtBin()))
        graphics=[]
        for g in fp.GraphicalItems():
            box=g.GetBoundingBox()
            graphics.append((g.GetClass(),box.GetX(),box.GetY(),box.GetWidth(),box.GetHeight()))
        zones=[]
        for z in fp.Zones():
            p=z.Outline()
            chains=[]
            for i in range(p.OutlineCount()):
                chain=p.COutline(i)
                chains.append([(chain.CPoint(j).x,chain.CPoint(j).y) for j in range(chain.PointCount())])
            zones.append((z.GetLayerSet().FmtBin(),chains))
        return {'position':[fp.GetPosition().x,fp.GetPosition().y],
                'rotation':fp.GetOrientationDegrees(),'layer':fp.GetLayer(),
                'FPID':fp.GetFPIDAsString(),'pads':sorted(pads),
                'graphics_bounds':sorted(graphics),'rule_area_points':zones}

    initial={f.GetReference():geometry(f) for f in source.GetFootprints()}
    assert len(initial)==150 and set(initial)<=set(assigned)
    staged=[]
    changed_nets=[]
    if create:
        assert not TARGET.exists(),'One-shot: preserve existing review; run verification instead'
        board=source
        present={f.GetReference():f for f in board.GetFootprints()}
        next_x=max(f.GetPosition().x for f in present.values())+pcb.FromMM(50)
        net_names=sorted({net for r in assigned.values() for net in r['pins'].values()})
        for name in net_names:
            if not board.FindNet(name):board.Add(pcb.NETINFO_ITEM(board,name))
        for ref,item in sorted(assigned.items()):
            if ref not in present:
                library,name=item['footprint'].split(':',1)
                directory=ROOT/'hardware/libraries/footprints/popcalc.pretty' if library=='popcalc' else K.parent/'share/kicad/footprints'/(library+'.pretty')
                fp=pcb.FootprintLoad(str(directory),name)
                assert fp,(ref,item['footprint'])
                fp.SetReference(ref)
                fp.SetFPID(pcb.LIB_ID(library,name))
                index=len(staged)
                fp.SetPosition(pcb.VECTOR2I(next_x+pcb.FromMM((index%7)*25),pcb.FromMM(35+(index//7)*25)))
                board.Add(fp);present[ref]=fp;staged.append(ref)
            fp=present[ref]
            assert fp.GetFPIDAsString()==item['footprint'],('Existing footprint change needs separate review',ref)
            numbers={p.GetNumber() for p in fp.Pads()}
            assert set(item['pins'])<=numbers,(ref,'missing numbered pads')
            unexpected=numbers-set(item['pins'])-{''}
            assert not unexpected,(ref,'Unmapped electrical pads',sorted(unexpected))
            fp.SetValue(item['value'])
            fp.SetPath(pcb.KIID_PATH(item['path']))
            for key,value in item['fields'].items():
                fresh=not fp.HasField(key)
                fp.SetField(key,value)
                if fresh:fp.GetField(key).SetVisible(False)
            for pad in fp.Pads():
                number=pad.GetNumber()
                if not number:continue
                name=item['pins'][number]
                old=pad.GetNetname()
                if old!=name:changed_nets.append({'ref':ref,'pad':number,'before':old,'after':name})
                pad.SetNet(board.FindNet(name))
        assert len(staged)==39
        pcb.SaveBoard(str(TARGET),board)
        (OUT/'creation.json').write_text(json.dumps({'output_sha256':sha(TARGET),
            'staged_refs':staged,'pad_net_changes':changed_nets},indent=2),encoding='utf8')
    assert TARGET.exists(),'Build the isolated review explicitly with--create'
    receipt=json.loads((OUT/'creation.json').read_text())
    assert sha(TARGET)==receipt['output_sha256'],'Review changed; preserve/inspect before verification'
    def validate(board):
        footprints=list(board.GetFootprints())
        current={f.GetReference():f for f in footprints}
        assert len(footprints)==len(current) and set(current)==set(assigned)
        pad_count=0;members=set();extra_blank_pads=[]
        for ref,item in assigned.items():
            fp=current[ref]
            assert fp.GetFPIDAsString()==item['footprint'] and fp.GetValue()==item['value']
            assert fp.GetPath().AsString()==item['path'],(ref,'Schematic path mismatch')
            for key,value in item['fields'].items():
                assert fp.GetField(key).GetText()==value,(ref,key)
            numbers={p.GetNumber() for p in fp.Pads()}
            assert set(item['pins'])<=numbers
            assert not numbers-set(item['pins'])-{''}
            for pad in fp.Pads():
                number=pad.GetNumber()
                if not number:
                    assert pad.GetNetCode()==0
                    extra_blank_pads.append({'ref':ref,'layers':pad.GetLayerSet().FmtBin()});continue
                assert pad.GetNetname()==item['pins'][number],(ref,number,pad.GetNetname())
                members.add((ref,number));pad_count+=1
            if ref in initial:assert geometry(fp)==initial[ref],('Existing geometry changed',ref)
        required={(ref,pin) for ref,r in assigned.items() for pin in r['pins']}
        assert members==required
        assert board.GetCopperLayerCount()==4 and not list(board.GetTracks()) and board.GetAreaCount()==0
        assert abs(pcb.ToMM(board.GetDesignSettings().GetBoardThickness())-1.6)<1e-9
        for ref in receipt['staged_refs']:
            assert current[ref].GetPosition().x>pcb.FromMM(140.3)
        return current,pad_count,members,extra_blank_pads
    board=pcb.LoadBoard(str(TARGET))
    current,pad_count,members,extra_blank_pads=validate(board)
    if '--fault-tests' in sys.argv:
        cases=['wrong_pin_net','fixed_switch_moved','wrong_value','wrong_path',
               'missing_component','duplicate_reference','staged_part_moved_inside','unnumbered_pad_given_net']
        detected=[]
        for case in cases:
            bad=pcb.LoadBoard(str(TARGET))
            fps={f.GetReference():f for f in bad.GetFootprints()}
            if case=='wrong_pin_net':next(iter(fps['SW4'].Pads())).SetNet(bad.FindNet('GND'))
            elif case=='fixed_switch_moved':
                f=fps['SW4'];pos=f.GetPosition();f.SetPosition(pcb.VECTOR2I(pos.x+pcb.FromMM(.1),pos.y))
            elif case=='wrong_value':fps['C401'].SetValue('WRONG')
            elif case=='wrong_path':fps['U401'].SetPath(pcb.KIID_PATH('/00000000-0000-0000-0000-000000000000'))
            elif case=='missing_component':bad.Remove(fps['R401'])
            elif case=='duplicate_reference':
                f=pcb.FootprintLoad(str(K.parent/'share/kicad/footprints/Resistor_SMD.pretty'),'R_0603_1608Metric')
                f.SetReference('R401');bad.Add(f)
            elif case=='staged_part_moved_inside':fps['C401'].SetPosition(pcb.VECTOR2I(pcb.FromMM(80),pcb.FromMM(80)))
            elif case=='unnumbered_pad_given_net':
                next(p for p in fps['U401'].Pads() if not p.GetNumber()).SetNet(bad.FindNet('GND'))
            try:validate(bad)
            except AssertionError:detected.append(case)
            else:raise AssertionError('Fault accepted: '+case)
        assert sha(TARGET)==receipt['output_sha256']
        (OUT/'native-fault-tests.json').write_text(json.dumps({'detected':detected,'count':len(detected),
            'in_memory_only':True,'source_and_review_files_unchanged':True,'physical_tested':False},indent=2),encoding='utf8')
    assert all(sha(ROOT/p)==h for p,h in plan['protected_sources'].items())
    report={'status':'PARTIAL SOURCE-RECONCILED REVIEW; NOT ROUTING/FABRICATION READY',
        'KiCad':pcb.GetBuildVersion(),'output':str(TARGET),'output_sha256':sha(TARGET),
        'source_footprints':len(desired),'loaded_footprints':len(current),
        'new_staged_components':receipt['staged_refs'],'unresolved_footprints':missing,
        'verified_source_ref_pin_memberships':len(members),'verified_physical_pads':pad_count,
        'existing150_positions_pad_geometry_graphic_bounds_rule_areas_preserved':True,
        'source_fields_values_paths_pads_checked_after_reopen':True,
        'unnumbered_no_net_pads_and_paste_apertures':extra_blank_pads,
        'pad_net_updates':len(receipt['pad_net_changes']),
        'existing_pad_net_updates':sum(r['ref'] in initial for r in receipt['pad_net_changes']),
        'new_pad_net_updates':sum(r['ref'] not in initial for r in receipt['pad_net_changes']),
        'layers':4,'thickness_mm':1.6,
        'tracks_vias_board_zones':0,'canonical_modified':False,'routing_submitted':False,
        'physical_tested':False,'parts_qualified_by_this_tool':False,
        'limits':['39added parts are staged off-board for future floorplanning, not approved placements',
                  '189assigned lands are source-derived; pad coverage does not prove manufacturer/DFM qualification',
                  'Nine unassigned footprints and their circuitry still prevent a complete routing input',
                  'J1 must be placed at its qualified mechanical interface before any automated layout',
                  'Existing inside-outline placements are preserved, not all approved as fixed for Quilter',
                  'Legacy unused net definitions are retained; every represented electrical pad matches current source',
                  'No unselected display/camera/motor component is introduced']}
    (OUT/'native-sync.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))


def main(create=False,fault_tests=False,drc=False):
    import sexpdata as sx
    import phase27_keyboard_alignment as align
    tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
    one=lambda x,k:next(z for z in x if tag(z)==k)
    protected=json.loads((BASE/'source-after.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    assert sha(INPUT)=='5676a4c1fffe4b8522657016a8395276f74f2bdb2c0eee7c8c8909f85706287d'
    conn=json.loads((BASE/'connectivity.json').read_text())
    netlist=sx.loads((BASE/'production.net').read_text())
    root_uuid=one(sx.loads((ROOT/'hardware/popcalc.kicad_sch').read_text()),'uuid')[1]
    components={}
    for c in one(netlist,'components')[1:]:
        ref=one(c,'ref')[1]
        fields={one(f,'name')[1]:f[2] if len(f)>2 else '' for f in one(c,'fields')[1:]}
        components[ref]={**conn[ref], 'fields':{k:v for k,v in fields.items() if k in ['MPN','Manufacturer','Datasheet','Description']},
            'path':'/'+root_uuid+one(one(c,'sheetpath'),'tstamps')[1]+one(c,'tstamps')[1]}
    assert len(components)==198
    plan={'protected_sources':protected,'aligned_input_sha256':sha(INPUT),'netlist_sha256':sha(BASE/'production.net'),
          'components':components}
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/'input-plan.json'
    if path.exists():assert json.loads(path.read_text())==plan,'Current source differs from review inputs'
    else:path.write_text(json.dumps(plan,indent=2),encoding='utf8')
    for suffix in ['.kicad_pro','.kicad_dru']:
        source=ROOT/('hardware/popcalc'+suffix);target=TARGET.with_suffix(suffix)
        assert not target.exists() or target.read_bytes()==source.read_bytes()
        if not target.exists():target.write_bytes(source.read_bytes())
    table=(ROOT/'hardware/fp-lib-table').read_text().replace('${KIPRJMOD}',(ROOT/'hardware').as_posix())
    (OUT/'fp-lib-table').write_text(table,encoding='utf8')
    command=[K/'python.exe',Path(__file__),'--native']+(['--create'] if create else [])+(['--fault-tests'] if fault_tests else [])
    if FLASH_SERIES:command.append('--flash-series')
    r=subprocess.run([str(x) for x in command],capture_output=True,text=True,encoding='utf8')
    (OUT/('create-command.json' if create else 'verify-command.json')).write_text(json.dumps({
        'command':[str(x) for x in command],'returncode':r.returncode,'output':r.stdout+r.stderr},indent=2),encoding='utf8')
    assert r.returncode==0,r.stdout+r.stderr
    # Independent stdlib key validator against native v12, preserving keymap/PCB.
    code=align.main(['--board',str(TARGET),'--output-dir',str(OUT/'alignment'),'--assert-aligned'])
    assert code==0
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    if drc:
        command=[str(K/'kicad-cli.exe'),'pcb','drc','--format','json','-o',
                 str(OUT/'review-drc.json'),str(TARGET)]
        bindings={str(p):sha(p) for p in [TARGET,TARGET.with_suffix('.kicad_pro'),TARGET.with_suffix('.kicad_dru')]}
        result=subprocess.run(command,capture_output=True,text=True,encoding='utf8')
        (OUT/'review-drc.log').write_text(result.stdout+result.stderr,encoding='utf8')
        assert result.returncode==0,result.stdout+result.stderr
        assert all(sha(Path(p))==h for p,h in bindings.items())
        report=json.loads((OUT/'review-drc.json').read_text())
        assert report['source']==TARGET.name
        assert set(report['included_severities'])=={'error','warning'} and not report['ignored_checks']
        (OUT/'drc-verification.json').write_text(json.dumps({
            'command':command,'returncode':result.returncode,'inputs_sha256':bindings,
            'report_sha256':sha(OUT/'review-drc.json'),'kicad_version':report['kicad_version'],
            'violations':report['violations'],'unconnected_items':len(report['unconnected_items']),
            'schematic_parity_requested':False,'rules_relaxed':False,
            'canonical_modified':False,'physical_tested':False},indent=2),encoding='utf8')
        assert all(sha(ROOT/p)==h for p,h in protected.items())
    print(r.stdout)


if __name__=='__main__':
    if '--native' in sys.argv:native('--create' in sys.argv)
    else:main('--create' in sys.argv,'--fault-tests' in sys.argv,'--drc' in sys.argv)
