"""Check recovery evidence consistency and inventory every deliverable; no generation."""
from pathlib import Path
import ast, collections, csv, hashlib, importlib.metadata, json, subprocess, sys
import sexpdata as sx

R=Path(__file__).resolve().parents[2]; V=R/'hardware/validation/handover-2026-10-20'
def read(p): return json.loads(p.read_text(encoding='utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def tag(x): return str(x[0]) if isinstance(x,list) and x else ''
def one(x,k): return next(v for v in x if tag(v)==k)
def net(path):
    d=sx.loads(path.read_text(encoding='utf8'))
    nets={one(n,'name')[1]:sorted((one(p,'ref')[1],str(one(p,'pin')[1])) for p in n if tag(p)=='node') for n in one(d,'nets')[1:]}
    comps={one(c,'ref')[1]:{'value':one(c,'value')[1], 'footprint':next((x[1] for x in c if tag(x)=='footprint'),'')} for c in one(d,'components')[1:]}
    return nets,comps
oldnets,oldcomps=net(R/'hardware/validation/phase8/after.net')
nets,comps=net(V/'current.net'); assert nets==oldnets and comps==oldcomps
assert len(nets)==164 and len(comps)==188
def violations(d): return [v for s in d['sheets'] for v in s['violations']]
erc=read(V/'erc.json'); strict=read(V/'erc-all-checks.json')
vv=violations(erc); ss=violations(strict)
assert len(vv)==221 and len(ss)==229 and not strict['ignored_checks']
assert all(v['severity']=='warning' for v in vv+ss)
uuids=lambda rows: {item['uuid'] for v in rows for item in v['items']}
assert uuids(vv)==uuids(violations(read(R/'hardware/validation/phase8/erc.json')))
assert uuids(vv)<=uuids(ss)
drc={}
for name in ['main','keyboard','usb','service']:
    fresh=read(V/f'drc-{name}.json'); prior=read(R/f'hardware/validation/phase10/drc-{name}.json')
    assert not fresh['ignored_checks'] and not fresh['violations']
    counts={k:len(fresh.get(k,[])) for k in ['violations','unconnected_items','schematic_parity']}
    assert counts=={k:len(prior.get(k,[])) for k in counts}
    drc[name]=counts
assert sum(x['unconnected_items'] for x in drc.values())==144
assert drc['main']['schematic_parity']==182
assigned=list(csv.DictReader((V/'footprints.csv').open()))
unassigned=[r['reference'] for r in assigned if r['load_status']=='UNASSIGNED'];assert len(unassigned)==13
assert read(R/'firmware/validation/preview-tests.json')['assertions']==68
assert 'PASS 376 assertions' in (R/'firmware/validation/host-tests.log').read_text()
builds={}
for profile in ['rev3','legacy']:
    folder=R/f'firmware/build-{profile}'; b=read(R/f'firmware/validation/idf-{profile}.json')
    assert b['status']=='PASS' and sha(folder/'popcalc.bin')==b['binary_sha256']
    assert all(sha(R/'firmware'/p)==h for p,h in b['source_sha256'].items())
    cfg=(folder/'sdkconfig').read_text()
    assert ('\nCONFIG_ESP32P4_SELECTS_REV_LESS_V3=y\n' in '\n'+cfg)==(profile=='legacy')
    assert all('\n'+s+'=y\n' not in '\n'+cfg for s in ['CONFIG_POPCALC_MATRIX_QUALIFIED','CONFIG_POPCALC_RENDER_DIAGNOSTIC','CONFIG_SPIRAM'])
    desc=read(folder/'project_description.json')
    builds[profile]=dict(status=b['status'],binary_bytes=b['binary_bytes'],binary_sha256=b['binary_sha256'],
        sdkconfig_sha256=sha(folder/'sdkconfig'),min_rev=desc['min_rev'],max_rev=desc['max_rev'],
        SDK_revision=desc['git_revision'],compiler=desc['c_compiler'],source_sha256=b['source_sha256'],
        command=[str(R/'.tools/idf-tools/python_env/idf6.1_py3.13_env/Scripts/python.exe'),
                 str(R/'.tools/idf/tools/idf.py'),'-B',str(folder),'-D','IDF_TARGET=esp32p4',
                 '-D',f'SDKCONFIG={folder/"sdkconfig"}','-D',f'SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.{profile}','build'],
        cwd=str(R/'firmware'),environment=dict(IDF_PATH=str(R/'.tools/idf'),IDF_TOOLS_PATH=str(R/'.tools/idf-tools'),
                    IDF_COMPONENT_MANAGER='0',GIT_CEILING_DIRECTORIES=str(R)),
        build_scope='Existing configuration incremental verification; no clean/reconfiguration/flash; prior full build logs preserved')
(V/'build-invocations.json').write_text(json.dumps(builds,indent=2)+'\n')
baseline={r['path']:r for r in read(V/'before-files.json')}
changed=[]; native=[]
for path,before in baseline.items():
    assert (R/path).is_file(),f'File removed: {path}'
    if sha(R/path)!=before['sha256']: changed.append(path)
    if Path(path).suffix in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_mod','.step']:
        assert sha(R/path)==before['sha256'],f'Native design changed: {path}'
        native.append(path)
paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=R).decode().split('\0')
inventory=[]
for path in sorted(set(p for p in paths if p and (R/p).is_file())):
    if path.endswith(('recovery-files.csv','recovery-consistency.json')): continue
    status='MODIFIED DURING RECOVERY' if path in changed else 'PRESERVED' if path in baseline else 'CREATED DURING RECOVERY'
    if path=='hardware/tools/recover_phase810.py': status='CREATED DURING RECOVERY (baseline captured after tool creation)'
    inventory.append(dict(path=path,status=status,bytes=(R/path).stat().st_size,sha256=sha(R/path)))
with (V/'recovery-files.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,fieldnames=['path','status','bytes','sha256']);w.writeheader();w.writerows(inventory)
parse_errors=[]
for row in inventory:
    p=R/row['path']
    if 'prior-evidence' in p.parts or 'erc-all-checks-project' in p.parts:continue
    try:
        if p.suffix=='.json': read(p)
        if p.suffix=='.py': ast.parse(p.read_text(encoding='utf-8-sig'))
    except Exception as e:parse_errors.append([row['path'],str(e)])
assert not parse_errors,parse_errors
result=dict(status='VERIFIED recovery consistency; hardware release BLOCKED',baseline_files=len(baseline),
            baseline_note='Includes initial recovery helper; previous-session created-versus-modified provenance unavailable: no Git commits',
            native_files_preserved=len(native),modified_files=changed,
            current_values_nets_and_footprints_match_phase8=True,refs=188,nets=164,
            ERC_default=dict(errors=0,warnings=221,ignored=erc['ignored_checks']),
            ERC_all_checks=dict(errors=0,warnings=229,ignored=[],additional='8 footprint_filter warnings'),
            DRC=drc,unassigned=unassigned,host_assertions=376,preview_checks=68,
            build_profiles=list(builds),sexpdata=importlib.metadata.version('sexpdata'),parse_errors=parse_errors,
            no_native_design_regeneration=True,no_physical_testing=True)
(V/'recovery-consistency.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
