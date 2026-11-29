"""Save verified archive back to the existing canonical model; audit protected files."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase26BCameraClosure'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected=json.loads((O/'baseline/protected-sha256.json').read_text())
canonical=R/'hardware/mechanical/fusion360/Phase26Prototype/native/popcalc_phase26_prototype.f3d'
backup=O/'baseline/popcalc_phase26_before_camera_closure.f3d'
assert sha(backup)==expected[str(canonical.relative_to(R))]
audit=json.loads((O/'reports/final-reopen-audit.json').read_text())
assert audit['reopened'] and not audit['interferences'] and not audit['errors']
source=O/'native/popcalc_phase26b_camera_closure.f3d'
shutil.copy2(source,canonical)
changed=[p for p,h in expected.items() if not (R/p).exists() or sha(R/p)!=h]
assert changed==[str(canonical.relative_to(R))],changed
report={'authorized_updated_canonical_archive':str(canonical),'sha256':sha(canonical),'recoverable_original':str(backup),'protected_files_checked':len(expected),'changed_protected_files':changed,'KiCad_changed':False,'Phase24B_changed':False}
(O/'reports/protected-files-final.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
