"""Loopback-only host UI, backed by the real compiled portable C++ application.

Python transports commands and converts native RGB PPM to PNG; it does not
calculate expressions or sample curves. No browser code substitutes math logic.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
import argparse,json,struct,subprocess,zlib,os
F=Path(__file__).resolve().parents[1]
RESOLUTIONS = ((800, 480), (854, 480), (1024, 600), (1280, 720))
def ppm_png(raw):
    magic,size,maximum,pixels=raw.split(b'\n',3);assert magic==b'P6' and maximum==b'255'
    w,h=map(int,size.split());assert (w,h) in RESOLUTIONS and len(pixels)==w*h*3
    def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    rows=b''.join(b'\0'+pixels[y*w*3:(y+1)*w*3] for y in range(h))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
class Session:
    def __init__(self,width=800,height=480):
        folder=Path(os.environ.get('POPCALC_SESSION_DIR',F/'preview-session'));folder.mkdir(parents=True,exist_ok=True)
        frames=Path(os.environ.get('POPCALC_FRAME_DIR',str(folder)));frames.mkdir(parents=True,exist_ok=True);self.frame=frames/'frame.ppm'
        self.settings_file=folder/'settings.json'
        # Frame delivery may use a small local scratch directory while the
        # authoritative native journal/photo repository remains on the SD card.
        self.process=subprocess.Popen([str(Path(os.environ.get('POPCALC_HOST_BINARY',F/'build-host/popcalc_host.exe'))),str(self.frame),str(width),str(height),str(folder/'frame.ppm.session')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.state=json.loads(self.process.stdout.readline())
        restored=any(folder.glob('frame.ppm.session.[01]'))
        try:
            if restored:raise ValueError('Native session is authoritative')
            if self.settings_file.stat().st_size>4096:raise ValueError('Settings too large')
            settings=json.loads(self.settings_file.read_text())
            for command in [f"precision {settings['precision']}",f"format {settings['number_format']}",'degrees' if settings['degrees'] else 'radians']:
                self.command(command)
        except (OSError,ValueError,KeyError,TypeError):pass
        self.graph_file=folder/'graph.json'
        try:
            if restored:raise ValueError('Native session is authoritative')
            if self.graph_file.stat().st_size>4096:raise ValueError('Graph too large')
            graph=json.loads(self.graph_file.read_text())
            if len(graph['functions'])!=4 or len(graph['viewport'])!=4:raise ValueError('Graph schema')
            for i,function in enumerate(graph['functions'],1):
                self.command(f"function {i} {function['expression']}");self.command(f"show {i} {int(bool(function['visible']))}")
            self.command('viewport '+' '.join(map(str,graph['viewport'])));self.command('grid on' if graph['grid'] else 'grid off');self.command('home')
        except (OSError,ValueError,KeyError,TypeError):pass
    def command(self,cmd):
        if not isinstance(cmd,str) or len(cmd)>512 or any(x in cmd for x in ['\n','\r','\0']):raise ValueError('Invalid command')
        self.process.stdin.write(cmd+'\n');self.process.stdin.flush();line=self.process.stdout.readline()
        if not line:raise RuntimeError('Native host stopped')
        self.state=json.loads(line)
        if cmd=='save settings' and self.state['command_status']=='OK' and not self.state.get('async_storage'):
            values={key:self.state[key] for key in ['degrees','precision','number_format']}
            temp=self.settings_file.with_suffix('.tmp');temp.write_text(json.dumps(values,indent=2));temp.replace(self.settings_file)
        if cmd=='save graph' and self.state['command_status']=='OK' and not self.state.get('async_storage'):
            values={key:self.state[key] for key in ['functions','viewport','grid']}
            temp=self.graph_file.with_suffix('.tmp');temp.write_text(json.dumps(values,indent=2));temp.replace(self.graph_file)
        return self.state
class Handler(BaseHTTPRequestHandler):
    session=None
    def send(self,data,kind,status=200):
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
    def allowed(self):return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
    def do_GET(self):
        if not self.allowed():return self.send(b'Forbidden','text/plain',403)
        path=self.path.split('?')[0]
        if path=='/':
            self.send_response(302)
            self.send_header('Location','https://michael201110.github.io/pop-calc/')
            self.end_headers()
            return
        if path=='/keymap.json':return self.send((F/'keymap.json').read_bytes(),'application/json')
        if path=='/api/state':return self.send(json.dumps(self.session.command('status')).encode(),'application/json')
        if path=='/frame.png':return self.send(ppm_png(self.session.frame.read_bytes()),'image/png')
        self.send(b'Not found','text/plain',404)
    def do_POST(self):
        origin=self.headers.get('Origin');expected={f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'}
        if not self.allowed() or (origin and origin not in expected):return self.send(b'Forbidden','text/plain',403)
        if self.path!='/api/command' or self.headers.get('Content-Type')!='application/json':return self.send(b'Invalid request','text/plain',400)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=4096:raise ValueError('Request too large')
            data=json.loads(self.rfile.read(n));state=self.session.command(data['command']);self.send(json.dumps(state).encode(),'application/json')
        except (ValueError,KeyError,TypeError):self.send(b'Invalid command','text/plain',400)
if __name__=='__main__':
    # Use the native 3D development viewer when its local assets are installed.
    if (F/'tools/model_preview.py').is_file() and (F/'model3d/popcalc.glb').is_file():
        import runpy
        runpy.run_path(str(F/'tools/model_preview.py'), run_name='__main__')
        raise SystemExit(0)
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--resolution', choices=[f'{width}x{height}' for width, height in RESOLUTIONS], default='800x480')
    a = parser.parse_args()
    width,height=map(int,a.resolution.split('x'))
    Handler.session=Session(width,height);server=HTTPServer(('127.0.0.1',a.port),Handler)
    print(f'pop!calc host simulation: http://127.0.0.1:{server.server_port} (no device testing)',flush=True)
    try:server.serve_forever()
    finally:Handler.session.process.terminate();server.server_close()
