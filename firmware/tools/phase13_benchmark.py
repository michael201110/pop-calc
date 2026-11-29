"""Repeatable changed-frame/idle native benchmark; no desktop-to-device extrapolation."""
from pathlib import Path
import json,os,platform,statistics,subprocess,tempfile,time
F=Path(__file__).resolve().parents[1];V=F/'validation/phase13/performance';V.mkdir(parents=True,exist_ok=True)
binary=Path(os.environ.get('POPCALC_HOST_BINARY',F/'build-host-phase13/popcalc_host.exe'))
def summary(values):
    return dict(min=min(values),median=statistics.median(values),p95=sorted(values)[int(.95*(len(values)-1))],max=max(values))
with tempfile.TemporaryDirectory(prefix='pc-bench-') as directory:
    folder=Path(directory);start=time.perf_counter_ns()
    p=subprocess.Popen([str(binary),str(folder/'frame.ppm'),'800','480',str(folder/'session')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    state=json.loads(p.stdout.readline());startup=(time.perf_counter_ns()-start)/1e6
    def send(command):
        start=time.perf_counter_ns();p.stdin.write(command+'\n');p.stdin.flush();s=json.loads(p.stdout.readline())
        assert s['command_status']=='OK',(command,s)
        return s,(time.perf_counter_ns()-start)/1e6
    records=[]
    for label,commands in [
        ('idle status',['status']),('changed expression',['expr 123+456','expr 456+123']),
        ('evaluation and changed history',['calc sin(pi/6)+ln(e)','calc cos(0)+ln(e)']),
        ('graph resampling and full raster',['graph sin(x)','pan 1 0','pan -1 0']),
        ('application navigation',['settings','home']),('explicit durable session save',['save session'])]:
        for i in range(3):state,_=send(commands[i%len(commands)])
        wall=[];dispatch=[];render=[];allocation=[];skipped_before=state['skipped_frames']
        for i in range(30):
            state,ms=send(commands[i%len(commands)]);wall.append(ms);dispatch.append(state['dispatch_ms']);render.append(state['frame_ms']);allocation.append(state['cpp_new_peak_bytes'])
        records.append(dict(workload=label,samples=30,roundtrip_ms=summary(wall),dispatch_ms=summary(dispatch),render_ms=summary(render),cpp_new_peak_requested_bytes=max(allocation),skipped_frames=state['skipped_frames']-skipped_before))
    p.stdin.write('quit\n');p.stdin.flush();p.wait(timeout=15)
report=dict(environment=platform.platform(),compiler='Zig 0.15.2 C++17 -O1',resolution=[800,480],warmups=3,samples=30,startup_process_and_first_ppm_ms=startup,
    method='perf_counter_ns command roundtrip includes native PPM only on changed frames; steady_clock dispatch/render; 0 render means skipped frame. C++ new tracker measures requested live/peak bytes, not malloc/OS/RSS or stack.',records=records,hardware_measurements=False)
(V/'benchmarks.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
