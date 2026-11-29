from pathlib import Path
import hashlib,json,shutil,datetime
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase26BCameraClosure'
for n in ['baseline','native','scripts','reports','views']:(O/n).mkdir(parents=True,exist_ok=True)
source=R/'hardware/mechanical/fusion360/Phase26Prototype/native/popcalc_phase26_prototype.f3d';backup=O/'baseline/popcalc_phase26_before_camera_closure.f3d'
assert not backup.exists(),'Do not overwrite the recoverable baseline'
paths=[p for p in (R/'hardware').rglob('*') if p.is_file() and ('.kicad_' in p.name or p.suffix=='.f3d')]
hashes={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
shutil.copy2(source,backup)
(O/'baseline/protected-sha256.json').write_text(json.dumps(hashes,indent=2))
(O/'baseline/record.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'protected_files':len(hashes)},indent=2))
print('Preserved Phase26 and protected',len(hashes),'source files')
