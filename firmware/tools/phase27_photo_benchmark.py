"""Bounded real-host photo decode workloads, not sensor or ESP32 benchmarks.

Creates deterministic original JPEGs on the SD card, imports them through the
actual CLI, then opens them through physical EXACT on the shared runtime. No
user photo repository is used. Temporary data is removed on normal completion.
"""
from pathlib import Path
import hashlib
import contextlib
import json
import os
import queue
import subprocess
import tempfile
import threading
import time
from PIL import Image, ImageDraw

FW=Path(__file__).resolve().parents[1]
HOST=FW/'build-host-phase13/popcalc_host.exe'
TOOL=FW/'build-host-phase13/popcalc_photo_tool.exe'
OUT=FW/'validation/phase27-continuation/photo-decode-workloads.json'
TEMP=Path(os.environ.get('POPCALC_BENCH_TEMP',r'D:/popcalc-offload/benchmark-temp'))
FRAME_TEMP=Path(os.environ.get('POPCALC_FRAME_TEMP',str(TEMP)))


def main():
    TEMP.mkdir(parents=True,exist_ok=True)
    FRAME_TEMP.mkdir(parents=True,exist_ok=True)
    records=[]
    with contextlib.ExitStack() as stack:
        base=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='jpeg-workloads-',dir=TEMP)))
        frames=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='preview-frames-',dir=FRAME_TEMP)))
        for width,height,quality in [(320,240,85),(1920,1080,70),(3280,2464,35)]:
            image=Image.frombytes('RGB',(width,height),bytes(
                channel for y in range(height) for x in range(width)
                for channel in ((3*x+5*y)%256,(7*x+2*y)%256,(x+11*y)%256)))
            # A broad flat centre provides an independent pixel smoke check;
            # the rest exercises nontrivial entropy, scaling and source size.
            ImageDraw.Draw(image).rectangle((width//3,height//3,2*width//3,2*height//3),fill=(37,66,145))
            original=base/f'{width}x{height}.jpg';image.save(original,'JPEG',quality=quality,subsampling=2)
            assert original.stat().st_size<=2*1024*1024
            reference=Image.open(original);reference.load();expected=reference.getpixel((width//2,height//2))
            photos=base/f'photos-{width}';work=frames/f'run-{width}';work.mkdir()
            imported=subprocess.run([str(TOOL),'--root',str(photos),'import',str(original)],
                                    capture_output=True,text=True,timeout=15)
            assert imported.returncode==0,imported.stderr
            identity=json.loads(imported.stdout)['imported']['id']
            env=os.environ.copy();env['POPCALC_PHOTO_DIR']=str(photos)
            process=subprocess.Popen([str(HOST),str(work/'frame.ppm'),'800','480',str(work/'session')],
                                     stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
            lines=queue.Queue()
            def read_output():
                for line in process.stdout:lines.put(line)
                lines.put(None)
            reader=threading.Thread(target=read_output);reader.start()
            def receive():
                line=lines.get(timeout=8)
                assert line is not None,'Native host stopped'
                return json.loads(line)
            def command(value):
                process.stdin.write(value+'\n');process.stdin.flush();return receive()
            def settle():
                deadline=time.monotonic()+5
                while time.monotonic()<deadline:
                    state=command('status')
                    if not state['photo_busy'] and not state['photo_queued'] and not state['photo_running']:
                        return state
                    time.sleep(.005)
                raise TimeoutError('Photo operation did not settle')
            try:
                receive()
                for key in (1,3,26,27):command(f'tap {key}')
                assert settle()['page']=='photos'
                begin=time.perf_counter_ns();command('tap 44');state=settle()
                roundtrip=(time.perf_counter_ns()-begin)/1e6
                assert state['photo_preview_visible'] and state['photo_preview_id']==identity,state['photo_status']
                actual=Image.open(work/'frame.ppm').getpixel((400,236))
                assert max(abs(a-b) for a,b in zip(actual,expected))<=9,(actual,expected)
                assert state['photo_preview_width']<=320 and state['photo_preview_height']<=240
                records.append({'source_dimensions':[width,height],'JPEG_quality':quality,
                    'JPEG_bytes':original.stat().st_size,'JPEG_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),
                    'preview_dimensions':[state['photo_preview_width'],state['photo_preview_height']],
                    'worker_read_validate_decode_ms':state['photo_ms'],'key_to_completed_host_roundtrip_ms':roundtrip,
                    'completed_frame_render_ms':state['frame_ms'],
                    'cpp_new_live_bytes':state['cpp_new_live_bytes'],'cpp_new_peak_requested_bytes':state['cpp_new_peak_bytes'],
                    'independent_centre_pixel_expected':expected,'actual_RGB565_frame_pixel':actual})
                command('tap 6');assert not command('status')['photo_preview_visible']
                process.stdin.write('quit\n');process.stdin.flush();process.wait(timeout=10)
                assert process.returncode==0
            finally:
                if process.poll() is None:process.kill();process.wait(timeout=10)
                reader.join(timeout=5)
                assert not reader.is_alive()
                process.stdin.close();process.stdout.close();process.stderr.close()
    report={'result':'PASS','scope':'Windows native shared runtime, physical-key dispatch and file repository; original software fixtures; no camera/device',
            'host_binary_sha256':hashlib.sha256(HOST.read_bytes()).hexdigest(),
            'tool_binary_sha256':hashlib.sha256(TOOL.read_bytes()).hexdigest(),
            'benchmark_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'concurrent_work':'Native Fusion validation may be active; these are workload observations, not latency guarantees',
            'temporary_photo_root':str(TEMP),'temporary_frame_root':str(FRAME_TEMP),
            'workloads':records,'physical_tested':False,'embedded_memory_measured':False}
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
