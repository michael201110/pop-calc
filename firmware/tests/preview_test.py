import os
"""Integration tests against the running loopback native preview (default8765)."""
from pathlib import Path
import json,math,statistics,sys,urllib.request,urllib.error
F=Path(__file__).resolve().parents[1];V=Path(os.environ.get('POPCALC_VALIDATION_DIR',F/'validation'));url=sys.argv[1] if len(sys.argv)>1 else os.environ.get('POPCALC_PREVIEW_URL','http://127.0.0.1:8765')
checks=0
def check(value):
    global checks
    checks+=1
    assert value,checks
def send(cmd):
    r=urllib.request.Request(url+'/api/command',json.dumps({'command':cmd}).encode(),{'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(r,timeout=15))
def frame(name):
    png=urllib.request.urlopen(url+'/frame.png',timeout=15).read();check(png.startswith(b'\x89PNG\r\n\x1a\n'));(V/name).write_bytes(png)
for command in ['approx','radians','format general','precision 12','home']:send(command)
check(json.load(urllib.request.urlopen(url+'/api/state'))['physical_testing'] is False)
for expr,want in [('2^3+sin(pi/2)',9),('sqrt(2)',math.sqrt(2)),('1.25e2/5',25),('-2^2',-4),('2^-2',.25)]:
    s=send('calc '+expr);check(math.isclose(float(s['result']),want,rel_tol=1e-10))
check(send('calc 1/0')['message']=='Division by zero');check(send('charge')['command_status']=='BLOCKED')
send('keyboard')
for i in range(1,50):
    s=send(f'tap {i}');check(s['last_key']==i and s['page']=='keyboard')
send('home');send('calc sqrt(2)+sin(pi/6)');frame('ui-home.png')
measure=[]
for function,name in [('x^2','square'),('sin(x)','sin'),('1/x','reciprocal')]:
    send('graph '+function);values=[send('status')['frame_ms'] for _ in range(20)]
    measure.append({'function':function,'samples':20,'min_ms':min(values),'median_ms':statistics.median(values),'max_ms':max(values),'scope':'Windows host CPU sampling+raster only; not target/display/transfer timing'})
    frame(f'ui-graph-{name}.png')
check(send('zoom 2')['command_status']=='OK');check(send('pan -1 1')['command_status']=='OK')
send('diagnostics');frame('ui-power.png');check(send('status')['battery_mv'] is None)
send('sleep');check(send('wake')['command_status']=='OK')
send('exam');s=send('status');check(s['restricted'] and not s['history'] and s['expression']=='')
try:
    r=urllib.request.Request(url+'/api/command',json.dumps({'command':'status'}).encode(),{'Content-Type':'application/json','Origin':'https://example.invalid'})
    urllib.request.urlopen(r);check(False)
except urllib.error.HTTPError as e:check(e.code==403)
send('home');send('calc sqrt(2)+sin(pi/6)')
report={'status':'PASS','assertions':checks,'resolution':[800,480],'benchmark':measure,'device_tests':False}
(V/'preview-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
