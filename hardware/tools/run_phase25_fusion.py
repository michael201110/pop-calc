"""Local Fusion MCP runner with a long CAD-operation timeout and durable responses."""
from pathlib import Path
import sys,json,datetime
from fusion_mcp_client import FusionMCP
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase25Calculator/reports'
p=Path(sys.argv[1]);m=FusionMCP();post=m.s.post
m.s.post=lambda *a,**kw:post(*a,**{**kw,'timeout':900})
r=m.call('fusion_mcp_execute',{'featureType':'script','object':{'script':p.read_text(encoding='utf8'),'readOnly':'--read-only' in sys.argv}})
(O/(p.stem+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')).write_text(json.dumps(r,indent=2),encoding='utf8')
print(json.dumps(r,ensure_ascii=True)[:18000])
assert not r.get('error') and not r.get('result',{}).get('isError'),'Fusion failed: see response'
for c in r.get('result',{}).get('content',[]):
 if c.get('type')=='text':
  v=json.loads(c['text']);assert v.get('success',True),v
