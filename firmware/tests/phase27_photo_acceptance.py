"""Real native process and physical-key media workflows; original host JPEG fixtures."""
from pathlib import Path
import hashlib,json,os,statistics,subprocess,tempfile,time
from PIL import Image

FW=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('POPCALC_VALIDATION_DIR',FW/'validation/phase27-continuation'))/'photo-keyboard'
OUT.mkdir(parents=True,exist_ok=True)
HOST=Path(os.environ.get('POPCALC_HOST_BINARY',FW/'build-host-phase13/popcalc_host.exe'))
TOOL=Path(os.environ.get('POPCALC_PHOTO_TOOL',FW/'build-host-phase13/popcalc_photo_tool.exe'))
checks=0;latencies=[];views=[];states=[]
def check(value,label):
    global checks
    checks+=1
    assert value,label
def tool(root,*command):
    result=subprocess.run([str(TOOL),'--root',str(root),*map(str,command)],capture_output=True,text=True,timeout=20)
    assert result.returncode==0,(result.stdout,result.stderr)
    return json.loads(result.stdout)
class Native:
    def __init__(self,work,photos,width=800,height=480):
        self.work=work;self.frame=work/'frame.ppm';self.dimensions=(width,height)
        env=os.environ.copy();env['POPCALC_PHOTO_DIR']=str(photos)
        self.process=subprocess.Popen([str(HOST),str(self.frame),str(width),str(height),str(work/'session')],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
        self.state=json.loads(self.process.stdout.readline())
    def send(self,command):
        begin=time.perf_counter_ns();self.process.stdin.write(command+'\n');self.process.stdin.flush()
        line=self.process.stdout.readline()
        if not line:raise RuntimeError(self.process.stderr.read())
        self.state=json.loads(line);latencies.append((time.perf_counter_ns()-begin)/1e6)
        return self.state
    def tap(self,reference):return self.send('tap '+str(reference))
    def photos(self):
        self.tap(1);self.tap(3);self.tap(26);self.tap(27)
        check(self.state['page']=='photos','physical SHIFT HOME / UP / OK opens actual Photos page')
        return self.settle()
    def settle(self):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            state=self.send('status')
            if not state['photo_busy'] and not state['photo_queued'] and not state['photo_running'] and state['photo_completed']>=state['photo_operation']:
                return state
            time.sleep(.005)
        raise RuntimeError('Photo worker did not reach a bounded completion')
    def shot(self,name):
        self.send('status')
        image=Image.open(self.frame);image.load()
        check(image.size==self.dimensions,'actual native media frame has expected dimensions')
        target=OUT/(name+'.png');image.save(target)
        views.append({'file':str(target.relative_to(FW.parent)),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
            'dimensions':self.dimensions,'scope':'native C++ framebuffer; host fixtures; no physical panel'})
        states.append({'view':name,'page':self.state['page'],'photo_status':self.state['photo_status'],
            'photo_count':self.state['photo_count'],'photo_ms':self.state['photo_ms'],
            'photo_job_bytes':self.state['photo_job_bytes'],'photo_repository_bytes':self.state['photo_repository_bytes'],
            'cpp_new_live_bytes':self.state['cpp_new_live_bytes'],'cpp_new_peak_bytes':self.state['cpp_new_peak_bytes']})
    def stop(self,forced=False):
        if forced:self.process.terminate()
        else:self.process.stdin.write('quit\n');self.process.stdin.flush()
        self.process.wait(timeout=20)
        self.process.stdin.close();self.process.stdout.close();self.process.stderr.close()

with tempfile.TemporaryDirectory(prefix='pc-media-') as temporary:
    base=Path(temporary);photos=base/'photos';work=base/'native';work.mkdir()
    first=base/'first.jpg';second=base/'second.jpg'
    Image.new('RGB',(8,6),(37,66,145)).save(first,'JPEG',quality=85)
    Image.new('RGB',(8,6),(161,172,239)).save(second,'JPEG',quality=85,progressive=True)
    before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (first,second)}
    for path in (first,second):
        decoded=Image.open(path);decoded.load();check(decoded.size==(8,6),'independent JPEG decoder validates original fixture')
    one=tool(photos,'import',first)['imported'];two=tool(photos,'import',second)['imported']
    n=Native(work,photos)
    try:
        state=n.photos();check(state['photo_count']==2 and state['photo_used_bytes']==first.stat().st_size+second.stat().st_size,'worker reports real persisted JPEG metadata and byte accounting')
        n.shot('photos-800x480')
        n.tap(44);state=n.settle()
        check(state['photo_preview_visible'] and state['photo_preview_id']==one['id'] and (state['photo_preview_width'],state['photo_preview_height'])==(8,6),'physical EXACT decodes the real baseline JPEG without a developer view command')
        actual=Image.open(n.frame);actual.load();reference=Image.open(first);reference.load()
        observed=actual.getpixel((400,236));expected=reference.getpixel((4,3))
        check(all(abs(a-b)<=9 for a,b in zip(observed,expected)),'displayed real JPEG centre matches independent libjpeg reference within RGB565 quantization')
        n.shot('jpeg-view-800x480');n.tap(6)
        check(not n.state['photo_preview_visible'] and not n.state['photo_delete_pending'],'physical BACK closes pixels without requesting deletion')
        n.tap(28);n.tap(44);state=n.settle()
        check(not state['photo_preview_visible'] and 'unsupported' in state['photo_status'].lower() and state['photo_count']==2,'progressive image remains stored while unsupported preview produces an explicit error')
        n.tap(27);state=n.settle()
        check(state['photo_selected']==1 and state['photo_status']=='Stored JPEG checksum verified','physical selection and equals execute checksum verification')
        n.tap(6);check(n.state['photo_delete_pending'],'physical delete prompts for explicit second key')
        n.shot('delete-confirmation-800x480')
        n.tap(26);check(not n.state['photo_delete_pending'],'navigation cancels deletion confirmation')
        n.tap(28);n.tap(6);n.tap(27);state=n.settle()
        check(state['photo_count']==1 and state['photos'][0]['id']==one['id'],'confirmed deletion preserves the other actual photo')
        n.tap(3);n.tap(1);n.tap(3);n.tap(26);n.tap(27)
        check(n.state['page']=='camera','physical Apps navigation opens Camera')
        n.tap(27);check(n.state['command_status']=='OK' and 'unavailable' in n.state['camera_motion'],'unqualified motor backend remains unavailable through physical input')
        for _ in range(3):n.tap(28)
        n.tap(27);check('not qualified' in n.state['message'],'capture does not substitute imported fixtures for sensor output')
        n.shot('camera-unavailable-800x480')
        n.tap(3)
    finally:n.stop()
    check(tool(photos,'list')['count']==1,'standalone repository survives complete calculator shutdown')
    for width,height in ((1024,600),(1280,720)):
        n=Native(work,photos,width,height)
        try:
            check(n.photos()['photo_count']==1,'photo catalog survives application restart at each resolution')
            n.shot(f'photos-{width}x{height}')
            n.tap(44);state=n.settle()
            check(state['photo_preview_visible'] and state['photo_preview_id']==one['id'],'actual decoded-image publication works at each supported resolution')
            n.shot(f'jpeg-view-{width}x{height}');n.tap(6)
        finally:n.stop()
    # Persisted corruption must be reported without erasing files or preventing calculation.
    actual=next(p for p in photos.glob('object-*.jpg') if p.read_bytes()==first.read_bytes())
    damaged=bytearray(actual.read_bytes());damaged[-3]^=1;actual.write_bytes(damaged)
    n=Native(work,photos)
    try:
        n.photos();n.tap(27);state=n.settle()
        check('integrity' in state['photo_status'].lower(),'corrupted JPEG yields explicit integrity failure')
        n.shot('photo-integrity-error-800x480')
        n.tap(44);state=n.settle()
        check(not state['photo_preview_visible'] and 'integrity' in state['photo_status'].lower(),'checksum failure cannot publish a decoded-image buffer')
        n.tap(3);n.tap(30);n.tap(27)
        check(n.state['page']=='home' and n.state['result']=='7','physical calculation still works after photo failure')
    finally:n.stop(True)
    check(actual.read_bytes()==damaged,'unexpected host stop does not silently format damaged photo storage')
    # Security-policy entry is test setup; subsequent media keys remain physical.
    n=Native(work,photos)
    try:
        n.send('exam');state=n.photos()
        check(state['photos']==[] and state['photo_count']==0 and state['photo_status']=='BLOCKED','restricted mode reveals no catalog names or metadata')
        n.tap(27);check(not n.state['photo_busy'],'restricted physical keys cannot schedule photo work')
        n.shot('photos-restricted-800x480')
    finally:n.stop()

report={'result':'PASS','checks':checks,'scope':'actual host subprocess, shared Runtime and 49-key dispatch; original imported JPEG fixtures; no camera/flash/USB hardware',
    'binary_sha256':hashlib.sha256(HOST.read_bytes()).hexdigest(),'tool_sha256':hashlib.sha256(TOOL.read_bytes()).hexdigest(),
    'fixture_sha256':before,'frames':views,'states':states,
    'host_roundtrip_ms':{'median':statistics.median(latencies),'p95':sorted(latencies)[int(.95*(len(latencies)-1))],'maximum':max(latencies)},
    'physical_tested':False,'flashed':False}
(OUT/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({key:report[key] for key in ('result','checks','scope','host_roundtrip_ms')},indent=2))
