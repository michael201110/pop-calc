"""Preserve the actual Phase25 archive and hash read-only electrical sources."""
from pathlib import Path
import hashlib,json,shutil,datetime
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase26Prototype'
for n in ['baseline','native','scripts','reports','views','exports/step','exports/print-provisional','exports/drawings']:(O/n).mkdir(parents=True,exist_ok=True)
source=R/'hardware/mechanical/fusion360/Phase25Calculator/native/popcalc_phase25_calculator.f3d'
backup=O/'baseline/popcalc_phase25_before_phase26.f3d'
assert not backup.exists(),'Baseline already exists; do not overwrite it'
shutil.copy2(source,backup)
paths=[p for p in (R/'hardware').rglob('*') if p.is_file() and '.kicad_' in p.name]
paths+=list((R/'hardware/mechanical/fusion360/Phase24Camera/native').glob('*.f3d'))+[source]
hashes={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
(O/'baseline/protected-sha256.json').write_text(json.dumps(hashes,indent=2))
(O/'baseline/record.json').write_text(json.dumps({'baseline_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':str(source),'archive_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'protected_files':len(hashes)},indent=2))
print('Baseline saved; protected files:',len(hashes))
