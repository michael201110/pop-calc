"""Continuous host scheduling, idle durability and responsiveness through the real process."""
from pathlib import Path
import json,os,statistics,subprocess,tempfile,time
F=Path(__file__).resolve().parents[1];V=F/'validation/phase14/process';V.mkdir(parents=True,exist_ok=True)
binary=Path(os.environ.get('POPCALC_HOST_BINARY',F/'build-host-phase13/popcalc_host.exe'))
checks=0;latencies=[];records=[]
def check(value,label):
    global checks
    checks+=1;assert value,label
class Native:
    def __init__(self,folder):
        self.folder=folder;self.process=subprocess.Popen([str(binary),str(folder/'frame.ppm'),'800','480',str(folder/'session')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.state=json.loads(self.process.stdout.readline())
    def send(self,cmd):
        begin=time.perf_counter_ns();self.process.stdin.write(cmd+'\n');self.process.stdin.flush();line=self.process.stdout.readline()
        if not line:raise RuntimeError(self.process.stderr.read())
        self.state=json.loads(line);latencies.append((time.perf_counter_ns()-begin)/1e6);return self.state
    def settle(self,kind):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            state=self.send('status')
            if kind=='save' and state['storage_status']=='OK' and state['save_completed']>=state['save_id']:return state
            if kind=='graph' and state['graph_samples_ready'] and state['graph_published']==state['graph_version']:return state
            if kind=='math' and state['job_status'] not in ('queued','running','cancelling'):return state
            time.sleep(.002)
        raise RuntimeError('Timed out waiting for '+kind)
    def stop(self,forced=False):
        if forced:self.process.terminate()
        else:self.process.stdin.write('quit\n');self.process.stdin.flush()
        self.process.wait(timeout=15)
with tempfile.TemporaryDirectory(prefix='pc-phase14-') as directory:
    folder=Path(directory);n=Native(folder)
    check(n.state['async_storage'],'async storage is the user-facing path')
    n.send('calc 1/3');n.send('store ans B');n.send('degrees');n.send('precision 9')
    # No stdin or API status commands: autonomous idle loop must commit the change.
    begin=time.monotonic();deadline=begin+5
    while time.monotonic()<deadline and not list(folder.glob('session.[01]')):time.sleep(.01)
    idle_save_ms=(time.monotonic()-begin)*1000
    check(bool(list(folder.glob('session.[01]'))),'idle autosave occurs without a polling client')
    time.sleep(.05);n.stop(True);n=Native(folder)
    check(n.state['degrees'] and n.state['precision']==9,'idle-committed preferences recover after forced stop')
    check(n.state['variables'][1]['exact']=='1/3' and len(n.state['history'])==1,'exact/history idle durability')
    n.send('approx');n.send('radians')
    for function in ('x^2','sin(x)','1/x','tan(x)','sin(x)/x'):
        start=len(latencies);n.send('graph '+function)
        for i in range(12):n.send('pan '+('0.25 0' if i%2==0 else '-0.125 0'))
        state=n.settle('graph')
        check(state['graph_published']==state['graph_version'],'latest viewport is published '+function)
        records.append(dict(workload=function,requests=12,roundtrip_median_ms=statistics.median(latencies[start:]),max_ms=max(latencies[start:]),graph_ms=state['graph_ms'],version=state['graph_version']))
    for i in range(10):n.send('replace diff '+('x^2' if i%2==0 else 'x^3'))
    state=n.settle('math');check('(3)*x^2' in state['tool_output'],'rapid replacement publishes newest result')
    last_id=state['operation_id'];n.send('async integral 0 1 sin(100000*x)');n.send('tap 7');state=n.settle('math')
    check(state['job_status']=='cancelled' and state['operation_id']>last_id,'physical AC cancels with stable operation ID')
    for i in range(20):n.send('calc '+str(i));n.send('save session')
    state=n.settle('save');check(len(state['history'])<=32,'history remains bounded during concurrent saves')
    check(state['save_completed']>=state['save_id'],'last buffered save is durably acknowledged')
    check(n.send('calc 6*7')['result']=='42','calculator responsive after save/compute stress')
    n.send('expr '+'x'*1024);check(n.state['command_status']=='INVALID','oversized stdin command rejected with bounded input buffer')
    check(n.send('calc 2+2')['result']=='4','input service recovers after oversized line')
    n.send('down 3');time.sleep(.85);state=n.send('status');n.send('up 3')
    check(state['page']=='apps','held HOME produces long press without manual tick commands')
    n.send('save session');n.settle('save');before=n.state['save_writes'];n.send('save session');n.send('status')
    check(n.state['save_writes']==before,'unchanged committed data avoids redundant flash writes')
    n.stop();n=Native(folder);check(n.state['variables'][1]['exact']=='1/3','graceful worker drain preserves exact variables');n.stop()
report=dict(status='PASS',checks=checks,idle_save_ms=idle_save_ms,roundtrip_ms=dict(median=statistics.median(latencies),p95=sorted(latencies)[int(.95*(len(latencies)-1))],max=max(latencies)),graph_workloads=records,scope='Windows native stdin/runtime/workers/file storage; no hardware execution')
(V/'results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
