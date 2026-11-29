from pathlib import Path
import sys,json,datetime
from fusion_mcp_client import FusionMCP
R=Path(__file__).resolve().parents[2];O=R/'hardware/mechanical/fusion360/Phase26CSidePower/reports'
p=Path(sys.argv[1]);script=p.read_text(encoding='utf8')
if '--batch' in sys.argv:
 i=sys.argv.index('--batch');a,b=int(sys.argv[i+1]),int(sys.argv[i+2]);script+=f'\ndef run(_context: str):\n batch({a},{b})\n'
script="import sys,importlib\nif 'p26c_common' in sys.modules: importlib.reload(sys.modules['p26c_common'])\n"+script
m=FusionMCP();post=m.s.post;m.s.post=lambda *a,**kw:post(*a,**{**kw,'timeout':1800})
answer=m.call('fusion_mcp_execute',{'featureType':'script','object':{'script':script,'readOnly':False}})
(O/(p.stem+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')).write_text(json.dumps(answer,indent=2))
print(json.dumps(answer,ensure_ascii=True)[:23000])
assert not answer.get('error') and not answer.get('result',{}).get('isError'),answer
for c in answer.get('result',{}).get('content',[]):
 if c.get('type')=='text':assert json.loads(c['text']).get('success',True),c
