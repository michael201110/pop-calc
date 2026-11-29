"""Phase 14 local evidence runner: builds/tests only; never flashes or probes devices."""
from pathlib import Path
import datetime,json,os,shutil,subprocess,sys,time
R=Path(__file__).resolve().parents[2];F=R/'firmware';mode=sys.argv[1]
V=F/'validation/phase14'/mode;V.mkdir(parents=True,exist_ok=True)
def run(name,args,env=None):
    start=time.monotonic();p=subprocess.run(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    (V/(name+'.log')).write_text(p.stdout,encoding='utf8')
    (V/(name+'.json')).write_text(json.dumps(dict(command=list(map(str,args)),returncode=p.returncode,seconds=time.monotonic()-start,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2))
    print(name,p.returncode,p.stdout[-1000:],flush=True)
    if p.returncode:raise SystemExit(p.returncode)
if mode in ('baseline','native'):
    for name,extra in [('native',[]),('ubsan',['--sanitize'])]:run(name,[sys.executable,F/'tools/build_host.py','--phase13']+extra)
    run('cmake',['cmake','--build',F/'build-cmake-host']);run('ctest',['ctest','--test-dir',F/'build-cmake-host','--output-on-failure'])
elif mode in ('baseline-target','target'):
    for profile in ('rev3','legacy'):
        run(profile,[sys.executable,F/'tools/build_idf.py',profile])
        shutil.copy2(F/f'validation/idf-{profile}.json',V/f'{profile}-build.json')
        shutil.copy2(F/f'validation/idf-{profile}.log',V/f'{profile}-compiler.log')
elif mode in ('baseline-live','live'):
    env=os.environ.copy();env['POPCALC_VALIDATION_DIR']=str(V)
    for name in ('preview_test','phase11_preview_test','phase12_preview_test'):run(name,[sys.executable,F/f'tests/{name}.py'],env)
    run('reference',[sys.executable,F/'tools/benchmark.py'],env)
elif mode in ('baseline-acceptance','acceptance'):
    run('process',[sys.executable,F/'tests/phase13_acceptance.py'])
    env=os.environ.copy();env['POPCALC_HOST_BINARY']=str(F/'build-host-phase13/popcalc_host.exe');env['POPCALC_VALIDATION_DIR']=str(V)
    run('host-modes',[sys.executable,F/'tests/host_modes_test.py'],env)
elif mode=='performance':
    run('build',[sys.executable,F/'tools/build_host.py','--phase13','--bench'])
    run('render-benchmark',[F/'build-host-phase13/popcalc_render_bench.exe'])
elif mode=='diagnostics':
    run('rev3-diagnostics',[sys.executable,F/'tools/build_idf.py','rev3','--diagnostics'])
elif mode=='phase14':
    run('process',[sys.executable,F/'tests/phase14_acceptance.py'])
else:raise SystemExit('baseline | native | baseline-target | target | baseline-live | live | baseline-acceptance | acceptance | phase14')
