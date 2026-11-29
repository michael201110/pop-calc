"""Attach actual hierarchical UUID paths without changing native physical geometry."""
from pathlib import Path
import hashlib,json
import pcbnew as p
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase10'
D=json.loads((V/'native-board-manifest.json').read_text(encoding='utf8'));paths=json.loads((V/'symbol-paths.json').read_text());old_manifest_hash=hashlib.sha256((V/'native-board-manifest.json').read_bytes()).hexdigest()
def fingerprint(b):
    rows=[]
    for f in b.GetFootprints():
        rows.append(('FP',f.GetReference(),f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer()))
        for pad in f.Pads():rows.append(('PAD',f.GetReference(),pad.GetNumber(),pad.GetPosition().x,pad.GetPosition().y,pad.GetSize().x,pad.GetSize().y,int(pad.GetShape()),pad.GetNetname()))
    for t in b.GetTracks():rows.append(('TRACK',t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetWidth(),t.GetLayer(),t.GetNetname()))
    for x in b.GetDrawings():
        bb=x.GetBoundingBox();rows.append(('DRAW',x.GetClass(),x.GetLayer(),bb.GetX(),bb.GetY(),bb.GetWidth(),bb.GetHeight()))
    return hashlib.sha256(json.dumps(sorted(rows,key=str)).encode()).hexdigest()
linked=0;checks={}
for name,info in D['boards'].items():
    path=HW/info['file'];b=p.LoadBoard(str(path));before=fingerprint(b)
    for f in b.GetFootprints():f.SetPath(p.KIID_PATH(paths[f.GetReference()]));linked+=1
    p.SaveBoard(str(path),b);r=p.LoadBoard(str(path));after=fingerprint(r);assert before==after
    for f in r.GetFootprints():assert f.GetPath().AsString()==paths[f.GetReference()]
    info['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();checks[name]={'before':before,'after':after,'geometry_identical':True}
assert linked==104
(V/'native-board-manifest.json').write_text(json.dumps(D,indent=2)+'\n',encoding='utf8')
new_manifest_hash=hashlib.sha256((V/'native-board-manifest.json').read_bytes()).hexdigest()
cad=json.loads((V/'cad-integration.json').read_text());assert cad['native_manifest_sha256']==old_manifest_hash
cad['native_manifest_sha256']=new_manifest_hash;cad['metadata_relink_geometry_unchanged']=checks;cad['pre_relink_manifest_sha256']=old_manifest_hash
(V/'cad-integration.json').write_text(json.dumps(cad,indent=2)+'\n')
(V/'hierarchy-link-audit.json').write_text(json.dumps({'linked_refs':linked,'physical_geometry_unchanged':checks,'old_manifest':old_manifest_hash,'new_manifest':new_manifest_hash},indent=2)+'\n')
print('104 native footprints linked to actual symbol UUID paths; physical fingerprints unchanged')
