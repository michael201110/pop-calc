"""Refresh current report pointers and record Phase20 source/evidence hashes."""
from pathlib import Path
import hashlib,json,shutil
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase20'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
a=read(V/'audit.json');assert a['status'].startswith('PASS')
baseline=read(V/'before-hashes.json')
for rel in ['hardware/popcalc.kicad_pcb','hardware/popcalc.kicad_pro','hardware/popcalc.kicad_dru']:
    assert sha(R/rel)==baseline[rel]
dest=H/'rev1/validation';updated=[]
for src,name in [('final.net','current.net'),('erc-final.json','erc.json'),
                 ('erc-expanded-final.json','erc-all-categories.json'),('pcb-drc.json','drc-main.json'),
                 ('netlist-audit.json','netlist-audit.json')]:
    shutil.copy2(V/src,dest/name);updated.append(dest/name)
current=read(dest/'audit.json');current.update(source_of_current_results='hardware/validation/phase20/',
    phase20_live_change='Six annotation blocks only;554pin/net memberships unchanged',
    phase20_storage_reference='Host-only fault tested; no firmware backend/partition change',
    hardware_readiness='DESIGN IN PROGRESS; required interface choices and physical qualification outstanding')
(dest/'audit.json').write_text(json.dumps(current,indent=2)+'\n');updated.append(dest/'audit.json')
files=[]
for rel,before in baseline.items():
    p=R/rel
    if sha(p)!=before:files.append(dict(path=rel,status='modified',before_sha256=before,sha256=sha(p)))
for p in [R/'docs/phase20-handover.md',*list((H/'tools').glob('*phase20*')),*list((H/'rev1/proposals/phase20').glob('*'))]:
    if p.is_file():files.append(dict(path=p.relative_to(R).as_posix(),status='created',sha256=sha(p)))
for p in [R/'README.md',H/'README.md',*updated]:files.append(dict(path=p.relative_to(R).as_posix(),status='updated entry/report',sha256=sha(p)))
evidence=[dict(path=p.relative_to(R).as_posix(),bytes=p.stat().st_size,sha256=sha(p))
          for p in sorted(V.rglob('*')) if p.is_file() and p.name!='final-manifest.json']
(V/'final-manifest.json').write_text(json.dumps(dict(date='2026-10-21',results=a,
    modified_or_created_files=files,evidence=evidence),indent=2)+'\n');print('Current evidence and Phase20 preservation manifest updated.')
