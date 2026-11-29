"""Execute a checked-in script through the local, running Fusion MCP service."""
from pathlib import Path
import datetime
import json
import sys
from fusion_mcp_client import FusionMCP

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/mechanical/fusion360/Phase27Prototype/reports'
source = Path(sys.argv[1])
script = source.read_text(encoding='utf8')
client = FusionMCP()
post = client.s.post
client.s.post = lambda *args, **kwargs: post(*args, **{**kwargs, 'timeout': 1800})
answer = client.call('fusion_mcp_execute', {
    'featureType': 'script',
    'object': {'script': script, 'readOnly': '--read-only' in sys.argv},
})
OUT.mkdir(parents=True, exist_ok=True)
(OUT / (source.stem + '-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '.json')).write_text(
    json.dumps(answer, indent=2), encoding='utf8')
print(json.dumps(answer, ensure_ascii=True)[:24000])
assert not answer.get('error') and not answer.get('result', {}).get('isError'), answer
for block in answer.get('result', {}).get('content', []):
    if block.get('type') == 'text':
        assert json.loads(block['text']).get('success', True), block
