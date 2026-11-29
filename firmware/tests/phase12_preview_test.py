import os
"""Live integration for the bounded advanced mathematics milestone."""
from pathlib import Path
import json,math,urllib.request
V=Path(os.environ.get('POPCALC_VALIDATION_DIR',Path(__file__).resolve().parents[1]/'validation/phase12'));V.mkdir(exist_ok=True)
url=os.environ.get('POPCALC_PREVIEW_URL','http://127.0.0.1:8765');checks=0
def send(command):
    req=urllib.request.Request(url+'/api/command',json.dumps({'command':command}).encode(),{'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req,timeout=20))
def check(value):
    global checks
    checks+=1;assert value,checks
def frame(name):
    data=urllib.request.urlopen(url+'/frame.png').read();check(data.startswith(b'\x89PNG'));(V/name).write_bytes(data)
for command in ['approx','format general','precision 12','radians','function 1 x^2','function 2 sin(x)','function 3 1/x','show 1 1','show 2 1','show 3 1','viewport reset']:
    check(send(command)['command_status']=='OK')
state=send('status');check(len(state['functions'])==4);frame('multi-graph.png');check(send('show 3 0')['functions'][2]['visible'] is False)
check(send('trace 2')['tool_output']=='x=2 y=0.5');check(send('function 5 x')['command_status']=='INVALID');check(send('viewport 1 1 0 1')['command_status']=='INVALID')
for function in ['x^2','sin(x)','1/x','tan(x)','sqrt(x)','ln(x)','sin(x)/x']:
    check(send('graph '+function)['page']=='graph')
    frame('graph-'+function.replace('/','_').replace('(','').replace(')','').replace('^','pow')+'.png')
for command,want in [('diff x^3+2*x','(3)*x^2+2'),('integrate cos(x)','sin(x)'),('simplify x+x','(2)*x')]:
    s=send(command);check(s['command_status']=='OK' and s['tool_output']==want)
frame('symbolic.png');s=send('simplify (x^2-1)/(x-1)');check(s['tool_output']=='x+1' and 'x != 1' in s['tool_conditions']);check(send('integrate sin(x^2)')['command_status']=='INVALID')
s=send('root 0 2 x^2-2');check(math.isclose(float(s['tool_output']),math.sqrt(2),rel_tol=1e-10));check(send('root -1 1 1/x')['command_status']=='INVALID');check(send('derivative 0 abs(x)')['command_status']=='INVALID');check(send('integral 0 1 x^2')['command_status']=='OK');check(send('minimum -1 5 (x-2)^2')['command_status']=='OK');frame('equations.png')
check(send('quadratic 1 0 1')['command_status']=='OK');check('i' in send('status')['tool_output'])
check(send('matrix new 2 2')['command_status']=='OK')
for r,c,v in [(1,1,4),(1,2,7),(2,1,2),(2,2,6)]:check(send(f'matrix set {r} {c} {v}')['command_status']=='OK')
check(send('matrix inverse')['tool_output']=='det = 10');frame('matrix.png');check(send('matrix new 9 9')['command_status']=='INVALID')
send('data clear confirm')
for v in range(1,6):check(send(f'data add {v}')['command_status']=='OK')
s=send('stats');check('MEAN 3' in s['tool_output'] and 'SAMPLE VAR 2.5' in s['tool_output']);frame('statistics.png')
send('expr 7');send('matrices');check(send('tap 27')['page']=='matrices');send('statistics');check(send('tap 27')['page']=='statistics')
send('exam');check(send('save graph')['command_status']=='BLOCKED');check(send('status')['tool_output']=='');check(send('charge')['command_status']=='BLOCKED')
send('home');send('calc 1/3+1/6');send('exact');frame('exact-home.png');send('approx')
(V/'preview-tests.json').write_text(json.dumps({'status':'PASS','checks':checks,'device_tests':False},indent=2)+'\n');print('PASS',checks,'Phase12 live checks')
