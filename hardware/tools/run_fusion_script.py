"""Execute a user-authorised native Fusion script and preserve its actual response."""
from pathlib import Path
import sys,json,datetime
from fusion_mcp_client import FusionMCP
p=Path(sys.argv[1]);read_only='--read-only' in sys.argv
m=FusionMCP();r=m.call('fusion_mcp_execute',{'featureType':'script','object':{'script':p.read_text(encoding='utf8'),'readOnly':read_only}})
v=Path(__file__).resolve().parents[1]/'validation/phase24';v.mkdir(exist_ok=True)
name=p.stem+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json';(v/name).write_text(json.dumps(r,indent=2)+'\n',encoding='utf8')
print(json.dumps(r,ensure_ascii=True)[:18000])
assert not r.get('error') and not r.get('result',{}).get('isError'), 'MCP operation failed; see saved response'
for c in r.get('result',{}).get('content',[]):
 if c.get('type')=='text':
  d=json.loads(c['text']);assert d.get('success',True),d
