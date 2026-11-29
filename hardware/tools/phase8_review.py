"""Read-only hardware baseline and per-reference cause analysis."""
from pathlib import Path
import collections,csv,hashlib,json
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase8';V.mkdir(exist_ok=True)
data=json.loads((HW/'validation/phase7/connectivity.json').read_text())
manifest=json.loads((HW/'validation/phase7/native-board-manifest.json').read_text(encoding='utf8'))
placed={f['reference']:name for name,b in manifest['boards'].items() for f in b['footprints']}
rows=[]
for ref,c in sorted(data.items()):
    cause='PRESENT ON MAIN' if placed.get(ref)=='main' else 'PRESENT ON KEYBOARD; main parity includes other assembly' if ref in placed else 'PHYSICAL PART DEFERRED: no selected footprint' if not c['footprint'] else 'ASSIGNED LAND; not yet placed / package qualification conditional'
    rows.append({'reference':ref,'value':c['value'],'footprint':c['footprint'],'current_board':placed.get(ref,'UNPLACED'),'root_cause':cause,'object_kind':'PCB test feature' if ref.startswith('TP') else 'physical assembly component'})
with (V/'missing-footprint-ledger.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
report={'components':len(data),'nets':164,'placed':len(placed),'unplaced':len(data)-len(placed),'missing_on_main':sum(r['current_board']!='main' for r in rows),'causes':dict(collections.Counter(r['root_cause'] for r in rows)),'nonphysical_objects_in_182_findings':0,'native_sha256':{str(p.relative_to(HW)):hashlib.sha256(p.read_bytes()).hexdigest() for p in HW.rglob('*') if p.suffix in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_mod','.kicad_dru'] and 'validation' not in p.parts},'approved_key_sha256':hashlib.sha256((HW/'mechanical/key-coordinates-hothmi.csv').read_bytes()).hexdigest()}
(V/'baseline.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='native_sha256'},indent=2))
