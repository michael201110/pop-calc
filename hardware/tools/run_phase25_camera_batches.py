from pathlib import Path
import json
from fusion_mcp_client import FusionMCP
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase25Calculator'
m=FusionMCP();post=m.s.post;m.s.post=lambda *a,**kw:post(*a,**{**kw,'timeout':900})
for start in range(0,25,5):
 script="import sys,importlib\nsys.path.insert(0,r'C:/Users/michael/Documents/GitHub/popcalc/hardware/mechanical/fusion360/Phase25Calculator/scripts')\nimport camera_batch;importlib.reload(camera_batch)\ndef run(_context: str):camera_batch.batch(%d,%d)\n"%(start,start+5)
 r=m.call('fusion_mcp_execute',{'featureType':'script','object':{'script':script}})
 (O/'reports'/f'camera-batch-{start:02d}-response.json').write_text(json.dumps(r,indent=2))
 assert not r.get('error') and not r.get('result',{}).get('isError'),r
 for c in r.get('result',{}).get('content',[]):
  if c.get('type')=='text':assert json.loads(c['text']).get('success',True),c
 print('Completed native camera positions',start,'through',start+4,flush=True)
poses=[]
for start in range(0,25,5):poses+=json.loads((O/'reports'/f'camera-batch-{start:02d}.json').read_text())
assert len(poses)==25
(O/'reports/camera-sweep.json').write_text(json.dumps(poses,indent=2))
print('25 native positions checked; hit positions:',sum(bool(p['hits']) for p in poses),flush=True)
