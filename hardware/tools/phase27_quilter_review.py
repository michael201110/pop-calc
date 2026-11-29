"""Prepare a keyboard-aligned Quilter REVIEW artifact, never save canonical PCB.

The owner's updated goal permits Quilter placement/routing assistance. This
artifact translates44 switches and their owned keepouts using native coordinates.
It deliberately does not synchronize unqualified/missing footprints or route.
"""
import hashlib
import json
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
import phase27_keyboard_alignment as alignment

ROOT=Path(__file__).resolve().parents[2]
OUT=Path('D:/popcalc-offload/phase27-quilter-review')
SOURCE=ROOT/'hardware/popcalc.kicad_pcb'
REVIEW=OUT/'popcalc-keyboard-aligned-REVIEW.kicad_pcb'
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def native():
    import pcbnew as pcb
    b=pcb.LoadBoard(str(REVIEW))
    original=pcb.LoadBoard(str(SOURCE))
    assert b.GetCopperLayerCount()==4 and not list(b.GetTracks()) and b.GetAreaCount()==0
    assert len(list(b.GetFootprints()))==150
    assert abs(pcb.ToMM(b.GetDesignSettings().GetBoardThickness())-1.6)<1e-9
    originals={fp.GetReference():fp for fp in original.GetFootprints()}
    pad_checks=0
    for fp in b.GetFootprints():
        ref=fp.GetReference()
        if ref not in alignment.EXPECTED:continue
        prior=originals[ref]
        dx=fp.GetPosition().x-prior.GetPosition().x
        dy=fp.GetPosition().y-prior.GetPosition().y
        old_pads,new_pads=list(prior.Pads()),list(fp.Pads())
        assert len(old_pads)==len(new_pads)==4
        assert fp.GetOrientationDegrees()==prior.GetOrientationDegrees()
        for a,c in zip(old_pads,new_pads):
            assert a.GetNumber()==c.GetNumber()
            assert c.GetPosition().x-a.GetPosition().x==dx
            assert c.GetPosition().y-a.GetPosition().y==dy
            assert a.GetSize().x==c.GetSize().x and a.GetSize().y==c.GetSize().y
            pad_checks+=1
    assert pad_checks==196
    (OUT/'native-review.json').write_text(json.dumps({'KiCad':pcb.GetBuildVersion(),
        'footprints':150,'layers':4,'thickness_mm':1.6,'tracks_vias_board_zones':0,
        'native_pad_rigid_translations_checked':pad_checks,
        'review_loaded':True,'board_saved':False},indent=2),encoding='utf8')


def main(drc=False):
    from phase27_key_pullups import block_end
    OUT.mkdir(parents=True,exist_ok=True)
    source_sha=sha(SOURCE)
    assert source_sha=='e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3'
    settings={}
    for suffix in ['.kicad_pro','.kicad_dru']:
        src=SOURCE.with_suffix(suffix);dest=REVIEW.with_suffix(suffix)
        data=src.read_bytes()
        assert not dest.exists() or dest.read_bytes()==data,'Preserve/inspect changed review settings'
        if not dest.exists():dest.write_bytes(data)
        settings[suffix]={'source':str(src),'sha256':sha(src),'review_byte_identical':True}
    table=(ROOT/'hardware/fp-lib-table').read_text().replace('${KIPRJMOD}',(ROOT/'hardware').as_posix())
    local=OUT/'fp-lib-table'
    assert not local.exists() or local.read_text()==table,'Preserve/inspect changed local table'
    if not local.exists():local.write_text(table,encoding='utf8')
    script=ROOT/'hardware/tools/phase27_keyboard_alignment.py'
    commands=[]
    def run(args,expect=0):
        result=subprocess.run([str(x) for x in args],capture_output=True,text=True,encoding='utf8')
        commands.append({'command':[str(x) for x in args],'exit_code':result.returncode,'output':result.stdout+result.stderr})
        (OUT/'commands.json').write_text(json.dumps(commands,indent=2),encoding='utf8')
        assert result.returncode==expect,commands[-1]
    run([sys.executable,script,'--output-dir',OUT/'baseline'])
    baseline=json.loads((OUT/'baseline/keyboard-alignment.json').read_text())
    assert baseline['unresolved_position_count']==44 and baseline['aligned_position_count']==5
    native_report=json.loads((ROOT/'hardware/validation/phase27/keyboard-native-current.json').read_text())
    assert native_report['version']==12 and native_report['key_cap_bore_centres_match']
    targets={row['switch']:row for row in baseline['keys']}
    text=SOURCE.read_bytes().decode('utf8')
    before=alignment.parse_sexpr(text)
    changes=[]
    # Work backwards so preceding byte positions remain stable.
    for match in reversed(list(re.finditer(r'\(footprint\s+"',text))):
        start=match.start();end=block_end(text,start)
        old=text[start:end]
        fp=alignment.parse_sexpr(old)
        ref=alignment.reference(fp)
        if ref not in targets:continue
        row=targets[ref]
        at=alignment.one(fp,'at')
        x,y=row['target_pcb_x_mm'],row['target_pcb_y_mm']
        if abs(float(at[1])-x)<1e-8 and abs(float(at[2])-y)<1e-8:continue
        direct=re.search(r'(?m)^(\t\t\(at )([^\r\n)]+)(\))',old)
        assert direct,ref
        parts=direct.group(2).split()
        assert list(map(float,parts[:2]))==list(map(float,at[1:3])),ref
        parts[:2]=[format(x,'.8f').rstrip('0').rstrip('.'),format(y,'.8f').rstrip('0').rstrip('.')]
        new=old[:direct.start(2)]+' '.join(parts)+old[direct.end(2):]
        dx,dy=Decimal(str(x))-Decimal(at[1]),Decimal(str(y))-Decimal(at[2])
        zones=alignment.children(fp,'zone')
        assert len(zones)==1 and alignment.children(zones[0],'keepout'),ref
        # KiCad board footprints store their rule-area polygon in global XY.
        # Preserve all rules/UUIDs and translate exactly the four existing points.
        zstart=new.index('(zone');zend=block_end(new,zstart)
        zone=new[zstart:zend]
        count=[0]
        def move_point(m):
            count[0]+=1
            return '(xy '+str((Decimal(m[1])+dx).normalize())+' '+str((Decimal(m[2])+dy).normalize())+')'
        changed_zone=re.sub(r'\(xy\s+([^\s)]+)\s+([^\s)]+)\)',move_point,zone)
        assert count[0]==4,ref
        new=new[:zstart]+changed_zone+new[zend:]
        text=text[:start]+new+text[end:]
        changes.append({'ref':ref,'from_mm':[float(at[1]),float(at[2])],'to_mm':[x,y]})
    assert len(changes)==44
    after=alignment.parse_sexpr(text)
    assert alignment.protected_fingerprint(before)==alignment.protected_fingerprint(after)
    candidate=text.encode('utf8')
    if REVIEW.exists() and REVIEW.read_bytes()!=candidate:
        assert sha(REVIEW)=='dcc0e7bb896fa6f49bf4b846ce0240859d9b08ae820554df4f7d2b3c1b734524','Unrecognized review change'
        previous=OUT/'before-keepout-repair.kicad_pcb'
        assert not previous.exists() or previous.read_bytes()==REVIEW.read_bytes()
        previous.write_bytes(REVIEW.read_bytes())
    if not REVIEW.exists() or REVIEW.read_bytes()!=candidate:REVIEW.write_bytes(candidate)
    run([sys.executable,script,'--board',REVIEW,'--baseline',OUT/'baseline/keyboard-alignment.json',
         '--output-dir',OUT/'aligned','--assert-aligned'])
    run([K/'python.exe',Path(__file__),'--native'])
    audit=json.loads(Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit/audit.json').read_text())
    refs=json.loads(Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit/connectivity.json').read_text())
    board_refs=set(alignment.footprints(after))
    absent=sorted(set(refs)-board_refs)
    assert len(absent)==48 and audit['native']['unassigned']
    assert sha(SOURCE)==source_sha
    report={'status':'INCOMPLETE REVIEW INPUT; NOT FOR ROUTING SUBMISSION OR FABRICATION',
        'source':str(SOURCE),'source_sha256_unchanged':source_sha,
        'review':str(REVIEW),'review_sha256':sha(REVIEW),'moves':changes,
        'rigid_switch_translations_only':True,'owned_keepout_polygons_translated_with_switches':44,
        '49_switch_centres_aligned':True,'fingerprint_version':2,
        'native_geometry_report_sha256':sha(ROOT/'hardware/validation/phase27/keyboard-native-current.json'),
        'missing_schematic_refs':absent,'unassigned_schematic_footprints':audit['native']['unassigned'],
        'quilter_project_url':'https://app.quilter.ai/projects/6addc287d631e06721f589d0',
        'quilter_draft_job_url':'https://app.quilter.ai/jobs/6addc287d631e06721f589d1/create/files',
        'routing_job_submitted':False,'canonical_PCB_saved':False,
        'DRC_settings_copies':settings,
        'limits':['Review artifact only;44 canonical switch mismatches remain until owner accepts changes',
                  'No schematic synchronization;48 missing refs and9 unresolved footprints block complete netlist',
                  'Existing other placements preserved; Quilter floorplan must distinguish fixed mechanical parts',
                  'Fabricator stackup/impedance and localTPS63070 clearance approval remain pending',
                  'Missing physical display/camera/motor/power qualification is not closed by an autorouter']}
    (OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    if drc:
        run([K/'kicad-cli.exe','pcb','drc','--format','json','-o',OUT/'review-drc.json',REVIEW])
        actual=json.loads((OUT/'review-drc.json').read_text())
        (OUT/'drc-verification.json').write_text(json.dumps({
            'review_sha256':sha(REVIEW),'violations':len(actual['violations']),
            'unconnected_items':len(actual['unconnected_items']),'DRC_settings_copies':settings,
            'schematic_parity':'Not requested for incomplete review artifact',
            'native_pad_checks':196,'routing_submitted':False},indent=2),encoding='utf8')
    (OUT/'commands.json').write_text(json.dumps(commands,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['moves','missing_schematic_refs']},indent=2))


if __name__=='__main__':
    native() if '--native' in sys.argv else main('--drc' in sys.argv)
