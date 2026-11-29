"""Validate saved evidence and mesh units; no CAD modelling or source mutation."""
from pathlib import Path
import hashlib,json,struct,math,collections
R=Path(__file__).resolve().parents[2];P=R/'hardware/mechanical/fusion360/Phase26Prototype'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
protected=json.loads((P/'baseline/protected-sha256.json').read_text())
changes=[name for name,digest in protected.items() if not (R/name).exists() or sha(R/name)!=digest]
assert not changes,changes
parts=json.loads((P/'reports/prototype-exports.json').read_text())['parts'];meshes=[]
for item in parts:
 p=Path(item['stl']);b=p.read_bytes();n=struct.unpack_from('<I',b,80)[0];assert len(b)==84+n*50
 points=[];edges=collections.Counter();volume6=0
 for i in range(n):
  values=struct.unpack_from('<12fH',b,84+i*50)
  tri=[tuple(values[3:6]),tuple(values[6:9]),tuple(values[9:12])];points.extend(tri)
  for a,c in zip(tri,tri[1:]+tri[:1]):edges[tuple(sorted((a,c)))]+=1
  a,c,e=tri;volume6+=a[0]*(c[1]*e[2]-c[2]*e[1])+a[1]*(c[2]*e[0]-c[0]*e[2])+a[2]*(c[0]*e[1]-c[1]*e[0])
 assert all(math.isfinite(v) for pt in points for v in pt)
 bounds=[min(pt[i] for pt in points) for i in range(3)]+[max(pt[i] for pt in points) for i in range(3)]
 delta=max(abs(a-c) for a,c in zip(bounds,item['component_bounds_mm']));assert delta<.05,(p,delta)
 bad=sum(v!=2 for v in edges.values());assert bad==0,(p,bad);assert volume6>0,(p,volume6)
 meshes.append({'file':str(p.relative_to(R)),'triangles':n,'mesh_bounds_mm':bounds,'max_bounds_difference_mm':delta,'nonmanifold_edge_count':bad,'oriented_volume_mm3':volume6/6,'sha256':sha(p)})
sweeps=[json.loads(p.read_text()) for p in sorted((P/'reports').glob('camera-sweep-??.json'))]
poses=[q for group in sweeps for q in group];assert len(poses)==25 and [p['travel_mm'] for p in poses]==[i/2 for i in range(25)]
assert all(not p['interferences'] for p in poses)
service=json.loads((P/'reports/service-and-key-checks.json').read_text());assert all(not p['interferences'] for p in service['service']+service['keys'])
assert len(service['subassembly_service'])==25 and all(not p['interferences'] for p in service['subassembly_service'])
native=json.loads((P/'reports/final-native-audit.json').read_text());assert native['native_archive_reopened_and_recomputed'] and not native['feature_errors_or_warnings'] and len(native['native_key_centres_checked'])==49
assert len(native['G2_outer_rims'])==2 and all(x['continuity']==2 and abs(x['radius_setting_mm']-1.5)<1e-6 for x in native['G2_outer_rims'])
individual=json.loads((P/'reports/individual-STEP-validation.json').read_text());assert len(individual)==6 and all(x['reopened_in_Fusion'] and x['max_bounds_difference_mm']<.002 for x in individual)
files=[{'file':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(P.rglob('*')) if p.is_file() and p.suffix.lower() in ('.f3d','.step','.stl','.dxf')]
report={'protected_files':len(protected),'protected_changes':changes,'meshes':meshes,'camera_positions':25,'rear_removal_positions':5,'key_positions_all49':3,'subassembly_service_positions':25,'native_reopen_verified':True,'individual_STEP_reopened':6,'artifacts':files,'physical_testing':False,'manufacturing_release':False}
(P/'reports/output-validation.json').write_text(json.dumps(report,indent=2))
inventory=[str(p.relative_to(R)) for p in sorted(P.rglob('*')) if p.is_file() and '__pycache__' not in p.parts]
inventory+=['hardware/tools/phase26_baseline.py','hardware/tools/run_phase26_fusion.py','hardware/tools/validate_phase26_outputs.py','docs/phase26-handover.md']
own=str((P/'reports/files-created-and-modified.json').relative_to(R))
if own not in inventory:inventory.append(own)
(P/'reports/files-created-and-modified.json').write_text(json.dumps({'scope':'Phase26 files created/maintained; prior repository uncommitted files preserved','files':sorted(inventory),'protected_source_changes':changes},indent=2))
print(json.dumps({'protected_unchanged':len(protected),'STL_checked':len(meshes),'camera_positions':25,'artifact_count':len(files)}))
