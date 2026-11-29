"""Real process restart with separate scratch frames and persistent user data."""
from pathlib import Path
import contextlib
import hashlib
import importlib.util
import json
import os
import tempfile

FW=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('POPCALC_VALIDATION_DIR',FW/'validation/phase27-continuation'))/'preview-paths.json'
spec=importlib.util.spec_from_file_location('phase27_preview_paths',FW/'tools/preview.py')
preview=importlib.util.module_from_spec(spec);spec.loader.exec_module(preview)
binary=FW/'build-host-phase13/popcalc_host.exe'
checks=0


def check(condition,message):
    global checks
    checks+=1
    assert condition,message


def stop(session):
    session.process.stdin.write('quit\n');session.process.stdin.flush()
    session.process.wait(timeout=15)
    check(session.process.returncode==0,'native shutdown safely flushes the authoritative journal')
    session.process.stdin.close();session.process.stdout.close()


with contextlib.ExitStack() as stack:
    preferred=Path(r'D:/popcalc-offload/benchmark-temp')
    data_root=Path(os.environ.get('POPCALC_BENCH_TEMP',str(preferred if preferred.is_dir() else tempfile.gettempdir())))
    data_root.mkdir(parents=True,exist_ok=True)
    data=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='pc-persistent-',dir=data_root)))
    frames=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='pc-frames-')))
    os.environ.update(POPCALC_SESSION_DIR=str(data),POPCALC_FRAME_DIR=str(frames),POPCALC_HOST_BINARY=str(binary))
    first=preview.Session()
    try:
        check(first.frame.parent==frames and first.settings_file.parent==data,'scratch frame and persistent settings use distinct configured directories')
        check(first.frame.is_file() and first.frame.stat().st_size<2*1024*1024,'small actual frame exists within the bounded single-frame budget')
        first.command('precision 7');first.command('calc 1/3')
    finally:stop(first)
    check(bool(list(data.glob('frame.ppm.session.[01]'))),'native journal remains at the existing authoritative persistent prefix')
    check(not list(frames.glob('*.session*')),'moving frame scratch does not relocate or duplicate the native journal')
    second=preview.Session()
    try:
        state=second.command('status')
        check(state['precision']==7 and any(h['expression']=='1/3' for h in state['history']),
              'actual application restart restores precision and history from the persistent data directory')
        check(second.frame.parent==frames,'restart continues using the configured scratch frame path')
    finally:stop(second)
    os.environ.pop('POPCALC_FRAME_DIR')
    third=preview.Session()
    try:
        check(third.frame.parent==data,'without override the original combined directory behavior remains compatible')
        check(third.command('status')['precision']==7,'default frame mode reuses the same already committed journal')
    finally:stop(third)

report={'result':'PASS','checks':checks,'scope':'real Windows preview/native subprocess and journal restart; no physical display or storage hardware',
        'host_binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
        'preview_source_sha256':hashlib.sha256((FW/'tools/preview.py').read_bytes()).hexdigest(),
        'test_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'physical_tested':False}
OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
