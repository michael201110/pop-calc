"""Publish current evidence and exact changed/new file hashes after acceptance."""
from pathlib import Path
import hashlib,json,shutil
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase19d'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
a=read(V/'audit.json');assert a['status'].startswith('PASS')
before=read(V/'before-hashes.json')
for name in ['hardware/popcalc.kicad_pcb','hardware/popcalc.kicad_pro','hardware/popcalc.kicad_dru']:
    assert sha(R/name)==before[name]
current=H/'rev1/validation'
for src,dest in [('final.net','current.net'),('erc-final.json','erc.json'),
                 ('erc-expanded-final.json','erc-all-categories.json'),('pcb-drc.json','drc-main.json'),
                 ('netlist-audit.json','netlist-audit.json')]:
    shutil.copy2(V/src,current/dest)
old=read(current/'audit.json')
old.update(source_of_current_results='hardware/validation/phase19d/',
           phase19d_review_fixture='2 baseline /0 scoped /2 negative-control; local exception NOT applied',
           hardware_readiness='DESIGN IN PROGRESS; physical qualification not performed')
(current/'audit.json').write_text(json.dumps(old,indent=2)+'\n')
files=[]
for name,h in before.items():
    p=R/name
    if sha(p)!=h:files.append(dict(path=name,status='modified',before_sha256=h,sha256=sha(p)))
for p in [R/'docs/phase19d-handover.md',H/'rev1/component-decisions.csv',
          *list((H/'tools').glob('*phase19d*')),*list((H/'rev1/proposals/phase19d').glob('*'))]:
    if p.is_file():files.append(dict(path=p.relative_to(R).as_posix(),status='created',sha256=sha(p)))
for p in [R/'README.md',H/'README.md',*[current/x for x in ['current.net','erc.json','erc-all-categories.json',
          'drc-main.json','netlist-audit.json','audit.json']]]:
    if p.is_file():files.append(dict(path=p.relative_to(R).as_posix(),status='updated report/entry',sha256=sha(p)))
evidence=[dict(path=p.relative_to(R).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
          for p in sorted(V.rglob('*')) if p.is_file() and p.name!='final-manifest.json']
(V/'final-manifest.json').write_text(json.dumps(dict(date='2026-10-21',results=a,
    modified_or_created_files=files,evidence=evidence),indent=2)+'\n')
print('Final current reports and SHA-256 manifest published; PCB/rules still byte-identical.')
