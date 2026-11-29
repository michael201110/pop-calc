"""Verify Rev1/Phase16 evidence and source identities; no design mutation or release."""
from pathlib import Path
import csv
import datetime
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
import sexpdata as sx

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'hardware';V=HW/'rev1/validation';M=HW/'mechanical/fusion360'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''


def main():
    audit=json.loads((V/'audit.json').read_text())
    assert (audit['placed'],audit['globally_unplaced'],audit['footprints_assigned'],audit['unassigned'])==(116,72,176,12)
    assert audit['pad_nets_checked']==407 and audit['key_centres_checked']==49
    erc={}
    for name,warnings in [('erc',221),('erc-all-categories',228)]:
        data=json.loads((V/f'{name}.json').read_text())
        findings=[x for sheet in data['sheets'] for x in sheet.get('violations',[])]
        assert not any(x['severity']=='error' for x in findings)
        assert sum(x['severity']=='warning' for x in findings)==warnings
        if name=='erc-all-categories':assert not data['ignored_checks']
        erc[name]={'errors':0,'warnings':warnings,'ignored_categories':len(data['ignored_checks'])}
    contract=json.loads((HW/'rev1/board-contract.json').read_text())
    for name,item in contract['boards'].items():
        path=HW/item['source'];assert sha(path)==item['sha256']
        drc=json.loads((V/f'drc-{name}.json').read_text())
        assert not drc['violations'] and not drc['ignored_checks']
        assert len(drc['unconnected_items'])==audit['boards'][name]['unconnected_items']
        tree=sx.loads(path.read_text(encoding='utf8'))
        setup=next(x for x in tree if tag(x)=='setup');stack=next(x for x in setup if tag(x)=='stackup')
        total=sum(float(z[1]) for layer in stack if tag(layer)=='layer' for z in layer if tag(z)=='thickness')
        assert abs(total-1.6)<1e-6,(name,total)
    assert audit['boards']['keyboard']['unconnected_items']==0
    assert sum(b['unconnected_items'] for b in audit['boards'].values())==21
    assert audit['boards']['main']['main_only_parity']==101+72
    step=json.loads((V/'step-reopen.json').read_text())
    assert len(step)==4 and all(x['assembly_STEP_reopened'] and x['xy_area_matches'] for x in step.values())
    for name,item in step.items():assert sha(HW/f'rev1/step/{name}-board-kicad.step')==item['source_sha256']
    cad=json.loads((M/'validation.json').read_text())
    assert cad['parameters_sha256']==sha(M/'parameters.json')
    assert cad['board_contract_sha256']==sha(HW/'rev1/board-contract.json')
    assert cad['builder_sha256']==sha(M/'build_mechanical.py')
    assert cad['master_dimensions']['size']==[95,180,14]
    assert cad['key_count']==49 and cad['approved_key_sha256']==audit['approved_key_sha256']
    assert not cad['seated_collisions'] and not cad['swollen_pack_collisions']
    for key in ('insertion','seating','camera'):
        assert all(not x.get('collisions',x.get('sleeve_collisions',[])) for x in cad[key])
    assert len(cad['insertion'])==12 and len(cad['seating'])==7 and len(cad['camera'])==7
    assert all(x['residual_mm']>0 for x in cad['tolerance_candidates'])
    assert cad['key_retention']['min_nominal_flange_gap_mm']>.19
    assert cad['key_retention']['min_nominal_hole_ligament_mm']>.39
    for item in cad['STEP_reopened']:assert sha(M/'exports'/item['file'])==item['sha256']
    assert len(cad['STEP_reopened'])==40
    # Drawing holes match the actual approved coordinate table and current allowance.
    svg=ET.parse(M/'drawings/dimensioned-front.svg').getroot()
    circles=list(svg.iter('{http://www.w3.org/2000/svg}circle'))
    keys=list(csv.DictReader((HW/'mechanical/key-coordinates-hothmi.csv').open()))
    assert len(circles)==len(keys)==49
    for circle,key in zip(circles,keys):
        assert math.isclose(float(circle.attrib['cx']),float(key['x'])+float(key['width'])/2)
        assert math.isclose(float(circle.attrib['cy']),float(key['y'])+float(key['height'])/2)
        assert math.isclose(float(circle.attrib['r']),(float(key['width'])+.6)/2)
    # Firmware is outside this change; confirm the actual source still matches built evidence.
    old=json.loads((ROOT/'firmware/validation/idf-rev3.json').read_text())
    for name,expected in old['source_sha256'].items():assert sha(ROOT/'firmware'/name)==expected,name
    assert 'PASS 1081 assertions' in (V/'firmware-native.log').read_text(encoding='utf8')
    netlist=json.loads((V/'netlist-audit.json').read_text());assert netlist['status']=='PASS'
    assert netlist['module_pads']==88 and netlist['key_paths']==49 and netlist['net_count']==164
    baseline=json.loads((V/'baseline/native-before.json').read_text());changes=[]
    for name,old_hash in baseline.items():
        path=ROOT/name;new_hash=sha(path)
        if old_hash!=new_hash:changes.append({'path':name.replace('\\','/'),'before_sha256':old_hash,'after_sha256':new_hash})
    assert len(changes)==5,changes
    with (V/'native-changes.csv').open('w',newline='',encoding='utf8') as stream:
        writer=csv.DictWriter(stream,fieldnames=changes[0]);writer.writeheader();writer.writerows(changes)
    inventory=[]
    source_paths=[ROOT/'README.md',HW/'README.md',ROOT/'docs/phases15-16-handover.md',HW/'docs/prototype-bom.csv',
                  HW/'docs/rev1-baseline.md',HW/'docs/phase15-summary.md',HW/'docs/phase16-summary.md',
                  *[ROOT/x['path'] for x in changes],*HW.glob('tools/*rev1*.py'),HW/'tools/replay_keyboard_routing.py',
                  *[p for p in M.rglob('*') if p.is_file() and '__pycache__' not in p.parts],
                  *[p for p in (HW/'rev1').rglob('*') if p.is_file() and 'validation' not in p.relative_to(HW/'rev1').parts]]
    for path in sorted(set(source_paths)):
        if path.is_file():inventory.append({'path':str(path.relative_to(ROOT)).replace('\\','/'),'bytes':path.stat().st_size,'sha256':sha(path)})
    (V/'file-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
    missing=[]
    for path in [ROOT/'docs/phases15-16-handover.md',HW/'docs/phase15-summary.md',HW/'docs/phase16-summary.md',M/'README.md',HW/'rev1/README.md']:
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf8')):
            if '://' not in target and not (path.parent/target.split('#')[0]).exists():missing.append((str(path),target))
    assert not missing,missing
    result={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'validation':'PASS: current saved files, evidence and geometry hashes verified',
            'phase15_classification':'DESIGN IN PROGRESS','phase16_classification':'PARTIAL executed source-CAD candidate; native Fusion execution pending',
            'electrical':audit,'ERC':erc,'native_files_modified':5,'native_fusion_created':False,'physical_tests':False,
            'mechanical_STEP_files_reopened':40,'board_STEP_assemblies_reopened':4,
            'firmware_sources_unchanged':True,'native_assertions_reexecuted':1081,
            'manufacturing_release':False,'charging_enabled':False,'purchased_or_ordered':False,
            'inventory_files':len(inventory)}
    (V/'final-manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
