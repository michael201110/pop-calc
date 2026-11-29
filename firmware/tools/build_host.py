"""Repeatable portable C++ builds and native correctness tests. No device access."""
from pathlib import Path
import json,subprocess,time,sys
if subprocess.run([sys.executable,str(Path(__file__).resolve().parent/'keymap.py'),'--check']).returncode:raise SystemExit(1)
sanitize='--sanitize' in sys.argv
phase13='--phase13' in sys.argv
address='--asan' in sys.argv
F=Path(__file__).resolve().parents[1];R=F.parent;out=F/(('build-host-sanitize' if sanitize else 'build-host')+('-phase13' if phase13 else '')+('-asan' if address else ''));out.mkdir(exist_ok=True)
V=F/('validation/phase13' if phase13 else 'validation');V.mkdir(parents=True,exist_ok=True)
zig=R/'.tools/zig/zig.exe'
if not zig.is_file():
    raise SystemExit('Workspace Zig is missing. Run python firmware/tools/bootstrap_tools.py zig, then rebuild.')
names=['board','calculator','input','display','power','storage','connectivity','camera','media','ui']
sources=[p for n in names for p in sorted((F/f'components/{n}').glob('*.cpp'))]
includes=['-I'+str(F/f'components/{n}/include') for n in names]
start=time.monotonic();log=[]
c_objects=[]
for n in names:
    for source in sorted((F/f'components/{n}').glob('*.c')):
        obj=out/(n+'-'+source.stem+'.o')
        cmd=[str(zig),'cc','-std=c99','-O1','-Wall','-Wextra','-Wpedantic']+(['-fsanitize=undefined','-fno-sanitize-recover=all'] if sanitize else [])+(['-fsanitize=address'] if address else [])+includes+['-c',str(source),'-o',str(obj)]
        p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);log.append(p.stdout)
        if p.returncode:print(p.stdout);raise SystemExit(p.returncode)
        c_objects.append(obj)
targets=[('popcalc_tests',F/'tests/tests.cpp'),('popcalc_host',F/'host/main.cpp'),('popcalc_photo_tool',F/'host/photo_tool.cpp')]
if '--bench' in sys.argv:targets.append(('popcalc_render_bench',F/'host/render_bench.cpp'))
for name,source in targets:
    extra=sorted((F/'tests').glob('phase*_tests.cpp')) if name=='popcalc_tests' else [F/'host/allocation.cpp'] if name in ('popcalc_host','popcalc_render_bench') else []
    cmd=[str(zig),'c++','-std=c++17','-O1','-Wall','-Wextra','-Wpedantic']+(['-fsanitize=undefined','-fno-sanitize-recover=all'] if sanitize else [])+(['-fsanitize=address'] if address else [])+includes+[str(x) for x in sources]+[str(source)]+[str(x) for x in extra]+list(map(str,c_objects))+['-o',str(out/f'{name}.exe')]
    p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);log.append(p.stdout)
    (V/('host-sanitize-build.log' if sanitize else 'host-build.log')).write_text('\n'.join(log))
    if p.returncode:print(p.stdout);raise SystemExit(p.returncode)
p=subprocess.run([str(out/'popcalc_tests.exe')],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
(V/('host-sanitize-tests.log' if sanitize else 'host-tests.log')).write_text(p.stdout);print(p.stdout)
report={'build':'PASS','tests':'PASS' if p.returncode==0 else 'FAIL','compiler':subprocess.check_output([str(zig),'version'],text=True).strip(),'seconds':round(time.monotonic()-start,3),'scope':'native Windows C++ host; no hardware results','targets':[name for name,source in targets]}
(V/('host-sanitize.json' if sanitize else 'host-build.json')).write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(p.returncode)
