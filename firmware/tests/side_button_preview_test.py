"""Exercise the host-only side button over loopback HTTP, without a proxy."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import urllib.request

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='popcalc-side-preview-') as folder:
    os.environ['POPCALC_SESSION_DIR'] = folder
    sys.path.insert(0, str(root / 'tools'))
    from preview import Handler, Session, HTTPServer
    Handler.session = Session()
    server = HTTPServer(('127.0.0.1', 0), Handler)
    worker = threading.Thread(target=server.serve_forever)
    worker.start()
    try:
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        def tap():
            request = urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/command',
                json.dumps({'command': 'side tap'}).encode(), {'Content-Type': 'application/json'})
            with client.open(request, timeout=10) as response:
                state = json.load(response)
            if state['command_status'] != 'OK':
                raise AssertionError(state['command_status'])
            return state['power_state']
        actual = [tap(), tap()]
        if actual != ['display_sleep', 'active']:
            raise AssertionError(actual)
        print('PASS: simulated side button sleeps and wakes the preview')
    finally:
        server.shutdown()
        worker.join(timeout=10)
        server.server_close()
        Handler.session.process.terminate()
        Handler.session.process.wait(timeout=10)
