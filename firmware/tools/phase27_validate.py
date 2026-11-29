"""Phase 27 build/test evidence; no serial access, flashing or physical claims."""
from pathlib import Path
import datetime
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from source_fingerprint import project_inputs,source_scope

ROOT=Path(__file__).resolve().parents[2]
FW=ROOT/'firmware'
mode=sys.argv[1] if len(sys.argv)>1 else 'native'
OUT=FW/'validation/phase27'/mode
OUT.mkdir(parents=True,exist_ok=True)
results=[]
build_jobs=int(os.environ.get('POPCALC_BUILD_JOBS','1'))
if not 1<=build_jobs<=16:raise SystemExit('POPCALC_BUILD_JOBS must be from1 to16')

def run(name,args,env=None):
    start=time.monotonic()
    process=subprocess.run(list(map(str,args)),cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    (OUT/(name+'.log')).write_text(process.stdout,encoding='utf8')
    record=dict(name=name,command=list(map(str,args)),returncode=process.returncode,seconds=round(time.monotonic()-start,3),utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (OUT/(name+'.json')).write_text(json.dumps(record,indent=2)+'\n')
    results.append(record)
    print(name,process.returncode,process.stdout[-1400:],flush=True)
    if process.returncode:
        (OUT/'results.json').write_text(json.dumps(results,indent=2)+'\n')
        # Keep the failure evidence when a later, justified retry refreshes the
        # main result files. This includes machine OOM/process-launch failures.
        failed=OUT/'failed-runs'/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')+'-'+name)
        failed.mkdir(parents=True,exist_ok=False)
        for suffix in ('.log','.json'):shutil.copy2(OUT/(name+suffix),failed/(name+suffix))
        raise SystemExit(process.returncode)

if mode=='native':
    for name,extra in [('native',[]),('ubsan',['--sanitize'])]:
        run(name,[sys.executable,FW/'tools/build_host.py','--phase13']+extra+(['--bench'] if name=='native' else []))
    run('render_bench',[FW/'build-host-phase13/popcalc_render_bench.exe'])
    run('cmake-configure',['cmake','-S',FW,'-B',FW/'build-cmake-host','-G','Ninja',
         '-DPOPCALC_HOST_BUILD=ON','-DCMAKE_C_COMPILER='+str(ROOT/'.tools/zig/zig.exe'),
         '-DCMAKE_C_COMPILER_ARG1=cc','-DCMAKE_CXX_COMPILER='+str(ROOT/'.tools/zig/zig.exe'),
         '-DCMAKE_CXX_COMPILER_ARG1=c++',
         '-DCMAKE_MAKE_PROGRAM='+str(ROOT/'.tools/idf-tools/tools/ninja/1.12.1/ninja.exe')])
    run('cmake',['cmake','--build',FW/'build-cmake-host','--parallel',str(build_jobs)])
    run('ctest',['ctest','--test-dir',FW/'build-cmake-host','--output-on-failure'])
elif mode=='target':
    for profile in ('rev3','legacy'):
        run(profile,[sys.executable,FW/'tools/build_idf.py',profile])
        shutil.copy2(FW/f'validation/idf-{profile}.json',OUT/f'{profile}-build.json')
        shutil.copy2(FW/f'validation/idf-{profile}.log',OUT/f'{profile}-compiler.log')
    run('diagnostics',[sys.executable,FW/'tools/build_idf.py','rev3','--diagnostics'])
    shutil.copy2(FW/'validation/idf-rev3-diagnostics.json',OUT/'diagnostics-build.json')
    shutil.copy2(FW/'validation/idf-rev3-diagnostics.log',OUT/'diagnostics-compiler.log')
elif mode=='acceptance':
    env=os.environ.copy()
    env['POPCALC_HOST_BINARY']=str(FW/'build-host-phase13/popcalc_host.exe')
    env['POPCALC_PHOTO_TOOL']=str(FW/'build-host-phase13/popcalc_photo_tool.exe')
    env['POPCALC_VALIDATION_DIR']=str(OUT)
    for test in ('phase13_acceptance','phase14_acceptance','host_modes_test','phase27_photo_tool_test','phase27_photo_acceptance','phase27_preview_paths_test'):
        run(test,[sys.executable,FW/f'tests/{test}.py'],env)
        if test=='phase13_acceptance':
            shutil.copytree(FW/'validation/phase13/acceptance',OUT/'keyboard-process',dirs_exist_ok=True)
        elif test=='phase14_acceptance':
            shutil.copy2(FW/'validation/phase14/process/results.json',OUT/'scheduling-results.json')
    run('keymap',[sys.executable,FW/'tools/keymap.py','--check'])
elif mode=='live':
    # Own the HTTP server and native subprocess explicitly, using isolated data
    # per suite because security tests intentionally enter restricted mode.
    spec=importlib.util.spec_from_file_location('phase27_preview',FW/'tools/preview.py')
    preview=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(preview)
    preview.Handler.log_message=lambda *args:None
    binary=FW/'build-host-phase13/popcalc_host.exe'
    os.environ['POPCALC_HOST_BINARY']=str(binary)
    for test in ('preview_test','phase11_preview_test','phase12_preview_test','benchmark'):
        evidence=OUT/test
        evidence.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='pc-phase27-live-') as temporary:
            os.environ['POPCALC_SESSION_DIR']=temporary
            preview.Handler.session=preview.Session()
            server=preview.HTTPServer(('127.0.0.1',0),preview.Handler)
            thread=threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                env=os.environ.copy()
                env['POPCALC_PREVIEW_URL']=f'http://127.0.0.1:{server.server_port}'
                env['POPCALC_VALIDATION_DIR']=str(evidence)
                script=FW/('tools/benchmark.py' if test=='benchmark' else f'tests/{test}.py')
                run(test,[sys.executable,script],env)
            finally:
                server.shutdown();thread.join();server.server_close()
                process=preview.Handler.session.process
                if process.poll() is None:
                    process.stdin.write('quit\n');process.stdin.flush()
                    process.wait(timeout=15)
                process.stdin.close();process.stdout.close()
else:
    raise SystemExit('native | target | acceptance | live')

if mode=='target':
    sources={}
    for profile,diagnostics in (('rev3',False),('legacy',False),('rev3',True)):
        sources.update({'firmware/'+name:sha for name,sha in project_inputs(FW,profile,diagnostics).items()})
    scope={'version':2,'profiles':['rev3','legacy','rev3-diagnostics'],'description':'Union of the exact project-input sets recorded separately in the three target build reports'}
else:
    sources={'firmware/'+name:sha for name,sha in project_inputs(FW).items()}
    scope=source_scope()
(OUT/'source-sha256.json').write_text(json.dumps(sources,indent=2)+'\n')
(OUT/'source-fingerprint-scope.json').write_text(json.dumps(scope,indent=2)+'\n')
(OUT/'binary-sha256.json').write_text(json.dumps({str(path.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(path.read_bytes()).hexdigest() for path in (FW/'build-host-phase13/popcalc_host.exe',FW/'build-host-phase13/popcalc_tests.exe',FW/'build-host-sanitize-phase13/popcalc_tests.exe') if path.is_file()},indent=2)+'\n')
(OUT/'results.json').write_text(json.dumps(results,indent=2)+'\n')
