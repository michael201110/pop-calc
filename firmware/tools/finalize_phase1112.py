"""Freeze validated milestone evidence and inventory; does not build or change designs."""
from pathlib import Path
import ast,csv,hashlib,json,re,shutil,subprocess
F=Path(__file__).resolve().parents[1];R=F.parent;V=F/'validation/phase12'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
baseline=read(F/'validation/phase11/baseline-hashes.json')
assert all((R/p).exists() for p in baseline),'A baseline file was removed'
native_assertions=int(re.search(r'PASS (\d+) assertions',(F/'validation/host-tests.log').read_text())[1])
assert native_assertions>=581 and f'PASS {native_assertions} assertions' in (F/'validation/host-sanitize-tests.log').read_text()
commands=sorted(V.glob('*-command.json'));assert len(commands)>=11
assert all(read(p)['returncode']==0 for p in commands)
profiles={}
for profile in ['rev3','legacy']:
    result=read(F/f'validation/idf-{profile}.json');assert result['status']=='PASS' and not result['flashed']
    assert all(sha(F/path)==h for path,h in result['source_sha256'].items())
    assert sha(F/f'build-{profile}/popcalc.bin')==result['binary_sha256']
    config=(F/f'build-{profile}/sdkconfig').read_text()
    assert ('\nCONFIG_ESP32P4_SELECTS_REV_LESS_V3=y\n' in '\n'+config)==(profile=='legacy')
    assert all('\n'+x+'=y\n' not in '\n'+config for x in ['CONFIG_POPCALC_MATRIX_QUALIFIED','CONFIG_POPCALC_RENDER_DIAGNOSTIC','CONFIG_SPIRAM'])
    for suffix in ['json','log']:shutil.copy2(F/f'validation/idf-{profile}.{suffix}',V/f'idf-{profile}.{suffix}')
    profiles[profile]={k:result[k] for k in ['status','binary_bytes','binary_sha256','flashed','hardware_tests']}
for name in ['host-build.json','host-build.log','host-tests.log','host-sanitize.json','host-sanitize-build.log','host-sanitize-tests.log']:
    shutil.copy2(F/'validation'/name,V/name)
bench=read(V/'benchmarks.json');assert bench['status']=='PASS' and bench['independent_reference_checks']==65
assert bench['host_executable_sha256']==sha(F/'build-host/popcalc_host.exe')
assert read(F/'validation/preview-tests.json')['assertions']==68
assert read(F/'validation/phase11/preview-tests.json')['checks']==24
assert read(V/'preview-tests.json')['checks']==66 and read(V/'host-modes-tests.json')['checks']==15
assert read(R/'hardware/validation/phase11-12/tolerance-candidates.json')['native_files_unchanged']==64
paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=R).decode().split('\0')
rows=[];syntax_errors=[]
for name in sorted(set(p for p in paths if p and (R/p).is_file())):
    if not (name.startswith('firmware/') or name.startswith('docs/phases11') or name in ['README.md','hardware/README.md','hardware/docs/phase11-12-hardware-status.md','hardware/tools/review_phase1112.py'] or name.startswith('hardware/validation/phase11-12/')):continue
    if name.endswith(('file-inventory.csv','final-validation.json')):continue
    p=R/name;h=sha(p);status='UNCHANGED' if baseline.get(name)==h else 'MODIFIED' if name in baseline else 'NEW / OUTSIDE FIRMWARE BASELINE'
    rows.append({'path':name,'status':status,'bytes':p.stat().st_size,'sha256':h})
    try:
        if p.suffix=='.json':read(p)
        if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'))
    except Exception as exc:syntax_errors.append([name,str(exc)])
assert not syntax_errors,syntax_errors
with (V/'file-inventory.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,fieldnames=['path','status','bytes','sha256']);w.writeheader();w.writerows(rows)
result={'status':'PASS validated partial milestone; full Phases11/12 PARTIAL; hardware BLOCKED',
 'native_assertions':native_assertions,'UBSan_assertions':native_assertions,'CTest_suites':1,
 'live_checks':{'original':68,'phase11':24,'phase12':66},'isolated_host_mode_checks':15,'independent_references':65,
 'benchmarks':len(bench['records']),'target_profiles':profiles,'source_sha256':{r['path']:r['sha256'] for r in rows if Path(r['path']).suffix in ['.cpp','.hpp','.py']},
 'memory_host':bench['memory'],'syntax_errors':syntax_errors,'physical_tests':False,
 'limitations':'No peak heap/stack measurement, hardware display/power qualification, general CAS/high precision, full persistent sessions or complete Phase11/12 feature set'}
(V/'final-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='source_sha256'},indent=2))
