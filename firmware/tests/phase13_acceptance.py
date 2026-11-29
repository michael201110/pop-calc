"""Real native process, scanner/key-only workflows, file restart/recovery and screen evidence."""
from pathlib import Path
import hashlib, importlib.util, json, os, subprocess, tempfile, time
F=Path(__file__).resolve().parents[1];V=F/'validation/phase13/acceptance';V.mkdir(parents=True,exist_ok=True)
binary=Path(os.environ.get('POPCALC_HOST_BINARY',F/'build-host-phase13/popcalc_host.exe'))
spec=importlib.util.spec_from_file_location('preview',F/'tools/preview.py');preview=importlib.util.module_from_spec(spec);spec.loader.exec_module(preview)
checks=0;timings=[];memory=[];captures={}
def check(value,reason):
    global checks
    checks+=1
    assert value,reason
class Native:
    def __init__(self,folder,width=800,height=480):
        self.frame=folder/'frame.ppm';self.base=folder/'session'
        start=time.perf_counter()
        self.process=subprocess.Popen([str(binary),str(self.frame),str(width),str(height),str(self.base)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.state=json.loads(self.process.stdout.readline());self.startup_ms=(time.perf_counter()-start)*1000
    def send(self,cmd):
        start=time.perf_counter();self.process.stdin.write(cmd+'\n');self.process.stdin.flush();line=self.process.stdout.readline()
        if not line:raise RuntimeError(self.process.stderr.read())
        self.state=json.loads(line);timings.append((time.perf_counter()-start)*1000);memory.append(self.state['cpp_new_peak_bytes']);return self.state
    def tap(self,n):return self.send(f'tap {n}')
    def tools(self):self.tap(1);self.tap(2)
    def text(self,text):
        keymap=json.loads((F/'keymap.json').read_text())
        for char in text:
            key=next(k for k in keymap if k['action']==char);self.tap(int(key['switch'][2:]))
    def wait(self):
        for _ in range(200):
            self.send('status')
            if self.state['job_status'] not in ('queued','running','cancelling'):return
            time.sleep(.002)
        raise RuntimeError('Worker timeout')
    def saved(self):
        for _ in range(500):
            self.send('status')
            if self.state['storage_status'] not in ('QUEUED','WRITING') and self.state.get('save_completed',0)>=self.state.get('save_id',0):return
            time.sleep(.002)
        raise RuntimeError('Storage timeout')
    def stop(self,kill=False):
        if kill:self.process.terminate()
        else:self.process.stdin.write('quit\n');self.process.stdin.flush()
        self.process.wait(timeout=15);self.process.stdin.close();self.process.stdout.close();self.process.stderr.close()
    def capture(self,name):
        for _ in range(500):
            self.send('status')
            if self.state.get('graph_status') not in ('queued','running'):break
            time.sleep(.002)
        data=preview.ppm_png(self.frame.read_bytes());(V/(name+'.png')).write_bytes(data);captures[name]=hashlib.sha256(data).hexdigest()
        self.send('status');check(preview.ppm_png(self.frame.read_bytes())==data,'idle screen deterministic '+name)

with tempfile.TemporaryDirectory(prefix='popcalc-phase13-') as directory:
    folder=Path(directory);n=Native(folder)
    startup=n.startup_ms
    # A: scientific entry, navigation, representation, history reuse; no developer math commands.
    n.tap(4);n.text('0)');n.text('+2');n.tap(25);n.tap(29);n.tap(27)
    check(n.state['result']=='2','scientific keyboard evaluation');n.capture('scientific')
    n.tap(44);check(n.state['exact_mode'],'exact key');n.tap(1);n.tap(23);n.capture('history');n.tap(27)
    check(n.state['expression']=='sin(0)+2','key history reuse')
    # B: fraction with a nested root and selected denominator.
    n.tap(7);n.tap(1);n.tap(12);n.text('2');n.tap(28);n.tap(10);n.text('4)');n.capture('fraction');n.tap(27)
    check(n.state['result']=='1','nested fraction keyboard evaluation')
    # D: select B, store exact 1/3, change settings and save via contextual tools.
    n.tap(7);n.text('1/3');n.tap(27);n.tools();n.tap(28);n.tap(27);n.tap(28);n.tap(17);n.tap(27);n.capture('variables')
    check(n.state['variables'][1]['exact']=='1/3','keypad exact variable storage')
    n.tap(3);n.tap(21);n.tap(29);n.tap(28);n.tap(29);n.capture('settings')
    n.tap(3);n.tools()
    for _ in range(5):n.tap(28)
    n.tap(27);n.saved();check(n.state['storage_status']=='OK','keypad explicit session save')
    saved=n.state;n.stop(kill=True) # Explicit saved generation survives an unexpected process stop.
    n=Native(folder)
    check(n.state['degrees'] and n.state['number_format']=='scientific','settings restored across process restart')
    check(n.state['variables'][1]['exact']=='1/3' and len(n.state['history'])==3,'history and exact variables restored')
    n.tap(2);n.tap(2) # ALPHA then ALPHA-mapped SW2 inserts B.
    n.tap(27);check(n.state['result']=='1/3','exact variable evaluation after restart '+str(n.state))
    # Save another generation, then corrupt only its committed slot.
    n.send('precision 9');n.send('save session');n.saved();n.stop(kill=True)
    slots=[p for p in folder.glob('session.[01]')]
    newest=max(slots,key=lambda p:int(p.read_text().split()[2]));newest.write_bytes(b'incomplete')
    n=Native(folder)
    check(n.state['storage_status']=='OK' and n.state['precision']==12,'corrupt newest generation restores previous committed state')
    n.send('approx');n.send('format general');n.send('radians');n.tap(7)
    # C: two functions, visibility, pan/zoom and trace by physical keys.
    n.text('x^2');n.tap(20);n.tap(17);n.tap(7);n.tap(4);n.text('x)');n.tap(27);n.tap(44);n.tap(25);n.tap(1);n.tap(26);n.capture('graph')
    check(n.state['page']=='graph' and not n.state['functions'][1]['visible'],'graph keyboard slots and visibility')
    n.tools();n.tap(27);n.text('0');n.tap(27);n.tap(29);n.capture('trace');check('x=' in n.state['tool_output'],'keyboard trace coordinates');n.tap(3)
    # Matrices: select app using existing application list, edit a cell.
    n.tap(1);n.tap(3)
    for _ in range(5):n.tap(28)
    n.tap(27);n.tap(7);n.text('4');n.tap(27);n.capture('matrix')
    check(n.state['page']=='matrices' and n.state['tool_output']=='Cell saved','matrix key entry')
    n.tools();n.tap(27);n.text('3');n.tap(27);n.text('3');n.tap(27)
    check(n.state['command_status']=='OK' and n.state['page']=='matrices','matrix dimensions through tools')
    # Stats: next app selection preserves last app index.
    n.tap(3);n.tap(1);n.tap(3);n.tap(28);n.tap(27);n.tap(7);n.text('1');n.tap(27);n.tap(7);n.text('3');n.tap(27);n.tap(44);n.wait();n.capture('statistics')
    check('MEAN 2' in n.state['tool_output'],'statistics keyboard summary')
    # F: actual input bound and recovery.
    n.send('expr '+'1'*257);check(n.state['command_status']=='INVALID','expression bound')
    n.send('calc 1/0');n.capture('error');check(n.state['message']=='Division by zero','domain error')
    n.send('calc 2+2');check(n.state['result']=='4','usable after resource/domain errors')
    # E: real worker execution and safe keyboard cancellation request.
    n.send('async integral 0 1 sin(100000*x)');n.tap(7)
    for _ in range(20):
        state=n.send('status')
        if state['job_status'] not in ('queued','running','cancelling'):break
        time.sleep(.005)
    check(state['job_status']=='cancelled','physical AC cancellation state')
    check(n.send('calc 6*7')['result']=='42','calculator usable after cancellation')
    n.stop()
    for width,height in [(800,480),(1024,600),(1280,720)]:
        n=Native(folder,width,height);n.send('calc (2^3)^(2)');n.capture(f'power-{width}x{height}')
        check(n.state['render_width']==width and n.state['render_height']==height,'resolution supported')
        before=n.state['skipped_frames'];n.send('status');check(n.state['skipped_frames']>before,'idle frame skipped')
        n.stop()
report=dict(status='PASS',checks=checks,scope='Native Windows process/scanner/renderer/file storage; no hardware',startup_ms=startup,
            command_roundtrip_ms=dict(min=min(timings),median=sorted(timings)[len(timings)//2],max=max(timings)),
            cpp_new_peak_requested_bytes=max(memory),screenshots=captures)
(V/'results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
