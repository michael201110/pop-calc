"""Log reproducible milestone commands; never flashes or changes hardware."""
from pathlib import Path
import datetime,json,subprocess,sys,time
F=Path(__file__).resolve().parents[1];R=F.parent;V=F/'validation/phase12';V.mkdir(exist_ok=True)
def run(name,args):
    start=time.monotonic();p=subprocess.run([str(a) for a in args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    (V/(name+'.log')).write_text(p.stdout,encoding='utf8');result={'command':[str(a) for a in args],'cwd':str(R),'returncode':p.returncode,'seconds':round(time.monotonic()-start,3),'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    (V/(name+'-command.json')).write_text(json.dumps(result,indent=2)+'\n');print(name,p.returncode,p.stdout[-600:],flush=True)
    if p.returncode:raise SystemExit(p.returncode)
step=sys.argv[1]
if step=='host':
    run('host-build',[sys.executable,F/'tools/build_host.py'])
    run('ubsan',[sys.executable,F/'tools/build_host.py','--sanitize'])
    run('cmake',['cmake','--build',F/'build-cmake-host'])
    run('ctest',['ctest','--test-dir',F/'build-cmake-host','--output-on-failure'])
elif step=='live':
    for name in ['preview_test','phase11_preview_test','phase12_preview_test','host_modes_test']:
        run(name,[sys.executable,F/f'tests/{name}.py'])
    run('benchmark',[sys.executable,F/'tools/benchmark.py'])
elif step=='target':
    for profile in ['rev3','legacy']:run('idf-'+profile,[sys.executable,F/'tools/build_idf.py',profile])
else:raise SystemExit('Choose host, live (server running), or target')
