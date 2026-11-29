import os
"""Live host benchmark and independent exact/numeric reference checks (stdlib only)."""
from pathlib import Path
from fractions import Fraction
import hashlib,json,math,platform,random,statistics,time,urllib.request
F=Path(__file__).resolve().parents[1];V=Path(os.environ.get('POPCALC_VALIDATION_DIR',F/'validation/phase12'));V.mkdir(exist_ok=True)
url=os.environ.get('POPCALC_PREVIEW_URL','http://127.0.0.1:8765')
def send(command):
    request=urllib.request.Request(url+'/api/command',json.dumps({'command':command}).encode(),{'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(request,timeout=30))
send('approx');send('precision 12');send('format general');send('radians')
cases=[('arithmetic','calc (2+3)*4','20'),('scientific','calc sin(pi/6)+ln(e)','1.5'),
       ('factorial','calc 20!','2.43290200818e+18'),('polynomial simplify','simplify (x+1)^4',None),
       ('symbolic derivative','diff sin(x^2)',None),('symbolic integral','integrate x^3',None),
       ('quadratic','quadratic 1 -3 2',None),('root','root 0 2 x^2-2',None),
       ('numerical integral','integral 0 1 x^2',None),('cold graph','graph sin(x)/x',None),
       ('warm graph','status',None),('application switching','apps',None)]
records=[]
for name,command,expected in cases:
    for _ in range(3):send(command)
    wall=[];dispatch=[];render=[]
    for _ in range(20):
        start=time.perf_counter_ns();state=send(command);wall.append((time.perf_counter_ns()-start)/1e6)
        assert state['command_status']=='OK',(command,state)
        if expected is not None:assert state['result']==expected,(command,state['result'])
        dispatch.append(state['dispatch_ms']);render.append(state['frame_ms'])
    def summary(v):return {'min_ms':min(v),'median_ms':statistics.median(v),'p95_ms':sorted(v)[18],'max_ms':max(v)}
    records.append({'case':name,'input':command,'samples':20,'correctness':'Expected result checked' if expected else 'Success status checked; numerical correctness covered by regression/reference suites',
                    'HTTP_command_roundtrip':summary(wall),'native_dispatch':summary(dispatch),'native_render':summary(render)})
random.seed(1112);send('exact');references=0
for _ in range(60):
    a,b,c,d=[random.randint(1,97) for _ in range(4)]
    expression=f'{a}/{b}+{c}/{d}';state=send('calc '+expression)
    assert Fraction(state['result'])==Fraction(a,b)+Fraction(c,d),(expression,state)
    references+=1
send('approx');send('precision 17')
for expr,want in [('sqrt(2)',math.sqrt(2)),('sin(pi/6)',.5),('ln(e)',1),('ncr(52,5)',2598960),('root(-27,3)',-3)]:
    state=send('calc '+expr);assert math.isclose(float(state['result']),want,rel_tol=3e-15,abs_tol=1e-15),(expr,state);references+=1
state=send('status');report={'status':'PASS','environment':platform.platform(),'compiler':'Zig0.15.2 C++17 -O1; same shared math/UI sources',
 'method':'3 warmups,20 timed samples per case; perf_counter_ns wall clock; steady_clock native dispatch and render. Single running host, no target measurements.',
 'limitations':'HTTP includes native PPM file output/transport; excludes PNG conversion and actual browser presentation. Dispatch combines parse/evaluate/action; not separate parser profiling. No peak heap/stack or leak measurement.',
 'hardware_tests':False,'HP_Prime_measurements':None,'records':records,'independent_reference_checks':references,
 'host_executable_sha256':hashlib.sha256(Path(os.environ.get('POPCALC_HOST_BINARY',F/'build-host/popcalc_host.exe')).read_bytes()).hexdigest(),
 'memory':{'framebuffer_bytes':state['framebuffer_bytes'],'application_object_bytes':state['application_object_bytes'],'graph_cache_bytes':state['graph_cache_bytes'],
           'higher_resolution_framebuffers':{'1024x600':1228800,'1280x720':1843200},'peak_dynamic_allocations':'NOT MEASURED'}}
(V/'benchmarks.json').write_text(json.dumps(report,indent=2)+'\n');send('precision 12');send('home');send('calc 1/3+1/6');send('exact')
print(json.dumps({'status':'PASS','benchmarks':len(records),'reference_checks':references,'memory':report['memory']},indent=2))
