from pathlib import Path
import json,hashlib
import sys
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[2]
O=R/'hardware/mechanical/fusion360/Phase25Calculator'
O.mkdir(exist_ok=True)
for d in ['native','scripts','reports','views']: (O/d).mkdir(exist_ok=True)
files=list(R.glob('**/*.kicad_*'))+list((R/'hardware/mechanical/fusion360/Phase24Camera/native').glob('*.f3d'))
baseline={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}
b=O/'reports/baseline.json'
if not b.exists(): b.write_text(json.dumps(baseline,indent=2))
paths=[Path(r'C:/Users/michael/.codex/attachments/843a4383-ac11-4a41-9677-f237160d611a/Pasted text.txt'),R/'docs/phase24b-handover.md',R/'docs/phase24-handover.md',R/'docs/phase21-handover.md',R/'hardware/rev1/board-contract.json',R/'hardware/mechanical/fusion360/drawings/approved-key-coordinates.csv']
for p in paths:
 print('\nFILE '+str(p)+'\n'+(p.read_text(encoding='utf-8')[:23000] if p.exists() else 'MISSING'))
print('\nTRACKER/DISPLAY FILES\n'+'\n'.join(str(p.relative_to(R)) for p in R.glob('hardware/**/*') if p.is_file() and any(x in p.name.lower() for x in ['tracker','hothmi','display-qualification'])))
