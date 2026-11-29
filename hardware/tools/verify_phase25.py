"""Read-only preservation and deliverable checks after native Fusion operations."""
from pathlib import Path
import json,hashlib,sys
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase25Calculator';P=O/'reports'
before=json.loads((P/'baseline.json').read_text());changes=[]
for name,h in before.items():
 p=R/name
 if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:changes.append(name)
assert not changes,changes
if '--preservation-only' in sys.argv:
 result={'protected_files_checked':len(before),'protected_KiCad_files':sum('.kicad_' in k for k in before),'changed_protected_files':changes,'PCB_sha256':hashlib.sha256((R/'hardware/popcalc.kicad_pcb').read_bytes()).hexdigest()}
 (P/'source-preservation.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result,indent=2));sys.exit(0)
keys=json.loads((P/'vertical-spacing-validation.json').read_text());assert keys['keys_checked']==49 and not keys['feature_errors']
result={'protected_files_checked':len(before),'protected_KiCad_files':sum('.kicad_' in k for k in before),'changed_protected_files':changes,'PCB_sha256':hashlib.sha256((R/'hardware/popcalc.kicad_pcb').read_bytes()).hexdigest(),'keys_verified_against_updated_CAD_proposal':49,'PCB_switch_alignment':'44 switches require manual position reconciliation; PCB preserved'}
for file in ['design-summary.json','native-reopen-validation.json','vertical-spacing-update.json','vertical-spacing-validation.json','indigo-palette.json','final-colour-reopen.json','static-interference.json','camera-sweep.json','battery-clearance.json','key-travel.json','parameter-tests.json','module-integration.json']:
 p=P/file
 result[file]=json.loads(p.read_text()) if p.exists() else 'NOT YET EXECUTED'
result['service-opening.json']='INVALIDATED: pose-restoration failure; assembled native archive recovered from prior checkpoint. No serviceability pass.'
(P/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
manifest=[]
paths=list(O.rglob('*'))+[R/'docs/phase25-handover.md']+list((R/'hardware/tools').glob('*phase25*.py'))
for p in sorted(set(paths)):
 if p.is_file() and '__pycache__' not in str(p) and p.name!='manifest.json':manifest.append({'file':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(P/'manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({k:v for k,v in result.items() if not k.endswith('.json')},indent=2));print('Manifest entries',len(manifest))
