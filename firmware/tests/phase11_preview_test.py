import os
"""Additional live native UI checks; run with preview.py already serving."""
from pathlib import Path
import json,urllib.request
V=Path(os.environ.get('POPCALC_VALIDATION_DIR',Path(__file__).resolve().parents[1]/'validation/phase11'));V.mkdir(exist_ok=True)
url=os.environ.get('POPCALC_PREVIEW_URL','http://127.0.0.1:8765');checks=0
def send(command):
    req=urllib.request.Request(url+'/api/command',json.dumps({'command':command}).encode(),{'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req,timeout=15))
def check(value):
    global checks
    checks+=1
    assert value,checks
def frame(name):
    data=urllib.request.urlopen(url+'/frame.png').read();check(data.startswith(b'\x89PNG'));(V/name).write_bytes(data)
send('home');send('approx');send('precision 12');send('format general');send('radians')
for expr,result in [('5!','120'),('ncr(10,3)','120'),('root(-8,3)','-2'),('50%*8','4')]:check(send('calc '+expr)['result']==result)
send('calc 1/3+1/6');s=send('exact');check(s['result']=='1/2' and s['exact_mode']);check(send('approx')['result']=='0.5')
send('expr ');s=send('edit fraction');check(s['expression']=='(0)/(1)' and s['cursor']!=s['anchor']);send('insert x^2+1');check(send('edit down')['command_status']=='OK');s=send('insert x+1');check(s['expression']=='(x^2+1)/(x+1)' and s['ast_valid']);frame('fraction.png')
check(send('calc 1e-999')['message']=='Numeric underflow');check(send('calc 2+2')['result']=='4')
send('history');frame('history.png');check(send('history clear')['command_status']=='BLOCKED');check(send('history recall')['page']=='home')
send('apps');frame('applications.png');send('tap 27');check(send('status')['page']=='home')
send('settings');send('precision 6');send('format engineering');check(send('calc 12345')['result']=='12.345e+3');check(send('precision 100')['command_status']=='INVALID');frame('calculation.png')
send('functions');frame('functions.png');send('settings');frame('settings.png');check(send('charge')['command_status']=='BLOCKED')
send('format general');send('precision 12');send('home');send('calc sqrt(2)+sin(pi/6)');frame('home.png')
(V/'preview-tests.json').write_text(json.dumps({'status':'PASS','checks':checks,'physical_testing':False},indent=2)+'\n');print('PASS',checks,'Phase11 live checks')
