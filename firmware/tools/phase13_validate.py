"""Phase 13 evidence runner. Build/test only; never accesses hardware."""
from pathlib import Path
import datetime, json, subprocess, sys, time
R=Path(__file__).resolve().parents[2]; F=R/'firmware'
mode=sys.argv[1]; V=F/'validation/phase13'/mode; V.mkdir(parents=True,exist_ok=True)
def run(name,args):
    start=time.monotonic()
    p=subprocess.run([str(a) for a in args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    (V/(name+'.log')).write_text(p.stdout,encoding='utf8')
    (V/(name+'.json')).write_text(json.dumps(dict(command=list(map(str,args)),returncode=p.returncode,seconds=time.monotonic()-start,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2))
    print(name,p.returncode,p.stdout[-1800:],flush=True)
    if p.returncode: raise SystemExit(p.returncode)
if mode in ('baseline','native'):
    run('native',[sys.executable,F/'tools/build_host.py','--phase13'])
    run('ubsan',[sys.executable,F/'tools/build_host.py','--phase13','--sanitize'])
    if mode=='native':
        run('cmake',['cmake','--build',F/'build-cmake-host'])
        run('ctest',['ctest','--test-dir',F/'build-cmake-host','--output-on-failure'])
elif mode in ('live','baseline-live'):
    for name in ('preview_test','phase11_preview_test','phase12_preview_test'):
        run(name,[sys.executable,F/f'tests/{name}.py'])
    run('reference',[sys.executable,F/'tools/benchmark.py'])
elif mode=='acceptance':
    run('acceptance',[sys.executable,F/'tests/phase13_acceptance.py'])
    run('benchmark',[sys.executable,F/'tools/phase13_benchmark.py'])
elif mode=='asan':
    run('asan',[sys.executable,F/'tools/build_host.py','--phase13','--asan'])
elif mode=='target':
    for profile in ('rev3','legacy'):run(profile,[sys.executable,F/'tools/build_idf.py',profile])
else: raise SystemExit('baseline | native | live | target')
