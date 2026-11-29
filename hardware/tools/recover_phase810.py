"""Non-generating handover checks. Keeps prior evidence and exact command logs."""
from pathlib import Path
import collections, datetime, hashlib, json, os, shutil, subprocess, sys, time

R = Path(__file__).resolve().parents[2]
V = R / 'hardware/validation/handover-2026-10-20'
K = Path(r'C:\Users\michael\AppData\Local\Programs\KiCad\10.0\bin')
V.mkdir(exist_ok=True)

def run(name, args, cwd=R):
    start = time.monotonic()
    p = subprocess.run([str(a) for a in args], cwd=cwd, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding='utf8', errors='replace')
    (V / (name + '.log')).write_text(p.stdout, encoding='utf8')
    result = dict(command=[str(a) for a in args], cwd=str(cwd), returncode=p.returncode,
                  seconds=round(time.monotonic()-start, 3),
                  finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (V / (name + '.command.json')).write_text(json.dumps(result, indent=2)+'\n')
    print(name, json.dumps(result), p.stdout[-1800:], flush=True)
    return p

step = sys.argv[1]
if step == 'inventory':
    if (V/'before-files.json').exists():
        raise SystemExit('Baseline already exists; do not overwrite it')
    paths = subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'], cwd=R).decode().split('\0')
    rows = [dict(path=p, bytes=(R/p).stat().st_size, sha256=hashlib.sha256((R/p).read_bytes()).hexdigest())
            for p in sorted(set(paths)) if p and (R/p).is_file() and not p.startswith('hardware/validation/handover-')]
    (V/'before-files.json').write_text(json.dumps(rows,indent=2)+'\n')
    for folder in ['firmware/validation','hardware/validation/phase8','hardware/validation/phase10']:
        shutil.copytree(R/folder, V/'prior-evidence'/folder)
    for args, name in [(['git','status','--short','--untracked-files=all'],'git-status'),
                       (['git','status','--short','--ignored'],'git-ignored'),
                       (['git','remote','-v'],'git-remotes')]: run(name,args)
    print('Baseline files:',len(rows))
elif step == 'host':
    p=run('host',[sys.executable,R/'firmware/tools/build_host.py'])
    if p.returncode: raise SystemExit(p.returncode)
    run('cmake-build',['cmake','--build',R/'firmware/build-cmake-host'])
    p=run('ctest',['ctest','--test-dir',R/'firmware/build-cmake-host','--output-on-failure'])
    raise SystemExit(p.returncode)
elif step in ['idf-rev3','idf-legacy']:
    p=run(step,[sys.executable,R/'firmware/tools/build_idf.py',step.split('-')[1]])
    raise SystemExit(p.returncode)
elif step == 'electrical':
    run('erc',[K/'kicad-cli.exe','sch','erc','--format','json','--severity-all','--exit-code-violations',
               '-o',V/'erc.json',R/'hardware/popcalc.kicad_sch'])
    run('net-export',[K/'kicad-cli.exe','sch','export','netlist','--format','kicadsexpr',
                      '-o',V/'current.net',R/'hardware/popcalc.kicad_sch'])
    run('net-audit',[sys.executable,R/'hardware/tools/check_netlist.py',V/'current.net',V/'circuit-audit.json'])
    run('footprints',[K/'python.exe',R/'hardware/tools/audit_footprints.py',
                      R/'hardware/validation/phase8/connectivity.json',V/'footprints.csv'])
    manifest=json.loads((R/'hardware/validation/phase10/native-board-manifest.json').read_text())
    for name, board in manifest['boards'].items():
        args=[K/'kicad-cli.exe','pcb','drc','--format','json','--severity-all',
              '--all-track-errors','--exit-code-violations']
        if name=='main': args+=['--schematic-parity']
        args+=['-o',V/f'drc-{name}.json',R/'hardware'/board['file']]
        run('drc-'+name,args)
    run('native-audit',[K/'python.exe',R/'hardware/tools/validate_phase10.py'])
elif step == 'preview':
    p=run('preview-tests',[sys.executable,R/'firmware/tests/preview_test.py'])
    raise SystemExit(p.returncode)
elif step == 'versions':
    idfpython=R/'.tools/idf-tools/python_env/idf6.1_py3.13_env/Scripts/python.exe'
    gcc=next((R/'.tools/idf-tools/tools/riscv32-esp-elf').rglob('riscv32-esp-elf-g++.exe'))
    ninja=R/'.tools/idf-tools/tools/ninja/1.12.1/ninja.exe'
    for name,args in [('python',[sys.executable,'--version']),('idf-python',[idfpython,'--version']),
                      ('zig',[R/'.tools/zig/zig.exe','version']),('gcc',[gcc,'--version']),
                      ('cmake',['cmake','--version']),
                      ('idf-cmake',[R/'.tools/idf-tools/tools/cmake/4.0.3/bin/cmake.exe','--version']),
                      ('ninja',[ninja,'--version']),
                      ('kicad',[K/'kicad-cli.exe','version']),('idf-packages',[idfpython,'-m','pip','freeze'])]:
        run('version-'+name,args)
    for name in ['idf','zig']:
        shutil.copy2(R/f'.tools/{name}-source.json',V/f'{name}-source.json')
    shutil.copy2(R/'.tools/idf/tools/tools.json',V/'idf-tools-manifest.json')
elif step == 'erc-all-checks':
    # Separate diagnostic copy: never change the approved native project's rules.
    dest=V/'erc-all-checks-project'
    dest.mkdir(exist_ok=True)
    for path in (R/'hardware').rglob('*.kicad_sch'):
        if 'validation' in path.relative_to(R/'hardware').parts: continue
        target=dest/path.relative_to(R/'hardware');target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,target)
    shutil.copytree(R/'hardware/libraries',dest/'libraries',dirs_exist_ok=True)
    for name in ['sym-lib-table','fp-lib-table']:
        if (R/'hardware'/name).exists(): shutil.copy2(R/'hardware'/name,dest/name)
    project=json.loads((R/'hardware/popcalc.kicad_pro').read_text())
    ignored=json.loads((V/'erc.json').read_text())['ignored_checks']
    project['erc']={'erc_exclusions':[],'meta':{'version':0},
                    'rule_severities':{item['key']:'warning' for item in ignored}}
    (dest/'popcalc.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
    run('erc-all-checks',[K/'kicad-cli.exe','sch','erc','--format','json','--severity-all',
                         '--exit-code-violations','-o',V/'erc-all-checks.json',dest/'popcalc.kicad_sch'])
elif step == 'native-positions':
    code="""import csv,json,pathlib,pcbnew as p
r=pathlib.Path.cwd();v=r/'hardware/validation/handover-2026-10-20'
b=p.LoadBoard(str(r/'hardware/pcb/popcalc-keyboard.kicad_pcb'))
fp={f.GetReference():f for f in b.GetFootprints()}
rows=list(csv.DictReader((r/'hardware/mechanical/key-coordinates-hothmi.csv').open()))
assert len(rows)==49
for row in rows:
 f=fp[row['switch']];pos=f.GetPosition()
 assert abs(p.ToMM(pos.x)-(float(row['x'])+float(row['width'])/2))<0.00001
 assert abs(p.ToMM(pos.y)-(float(row['y'])+float(row['height'])/2))<0.00001
result={'status':'PASS','approved_key_centres_checked':49,'scope':'Saved native switch centres against approved physical CSV'}
(v/'native-key-positions.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
"""
    p=run('native-positions',[K/'python.exe','-c',code]);raise SystemExit(p.returncode)
else: raise SystemExit('Unknown step')
