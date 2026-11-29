"""Resolution and host adapter persistence tests using an isolated session directory."""
from pathlib import Path
import importlib.util,json,shutil,struct,tempfile,os,time
F=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pc_preview',F/'tools/preview.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
checks=0
with tempfile.TemporaryDirectory(prefix='popcalc-host-') as directory:
    isolated=Path(directory);(isolated/'build-host').mkdir();shutil.copy2(F/'build-host/popcalc_host.exe',isolated/'build-host/popcalc_host.exe');module.F=isolated
    for width,height in [(800,480),(1024,600),(1280,720)]:
        session=module.Session(width,height)
        try:
            assert session.state['render_width']==width and session.state['render_height']==height;checks+=1
            png=module.ppm_png(session.frame.read_bytes());assert struct.unpack('>II',png[16:24])==(width,height);checks+=1
            session.command('precision 6');session.command('format engineering');session.command('degrees');session.command('save settings')
            session.command('function 1 x^2');session.command('function 2 sin(x)');session.command('show 2 0');session.command('save graph')
            for _ in range(500):
                state=session.command('status')
                if state['storage_status'] not in ('QUEUED','WRITING') and state.get('save_completed',0)>=state.get('save_id',0):break
                time.sleep(.002)
            assert session.state['storage_status']=='OK'
        finally:session.process.terminate();session.process.wait(timeout=10)
        restored=module.Session(width,height)
        try:
            assert restored.state['precision']==6 and restored.state['number_format']=='engineering' and restored.state['degrees'];checks+=1
            assert restored.state['functions'][0]['expression']=='x^2' and not restored.state['functions'][1]['visible'];checks+=1
            assert restored.command('exam')['restricted'] and restored.command('save graph')['command_status']=='BLOCKED';checks+=1
        finally:restored.process.terminate();restored.process.wait(timeout=10)
V=Path(os.environ.get('POPCALC_VALIDATION_DIR',F/'validation/phase12'));V.mkdir(exist_ok=True);(V/'host-modes-tests.json').write_text(json.dumps({'status':'PASS','checks':checks,'scope':'Isolated host subprocesses / no hardware'},indent=2)+'\n');print('PASS',checks,'resolution/persistence checks')
