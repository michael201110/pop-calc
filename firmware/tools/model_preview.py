"""Interactive 3D model viewer with the live firmware screen in the model.

Serves firmware/model3d/ (HTML, three.js vendor modules, GLB model, key map)
and bridges the browser to the real native host binary (popcalc_host.exe)
through the same Session helper used by preview.py.

    python firmware/tools/model_preview.py --port 8765

Open http://127.0.0.1:8765 . Loopback only; no device flashing or hardware.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse
import json
import os
import sys
import tempfile
import threading

F = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview  # noqa: E402

ASSETS = F / "model3d"
MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json",
    ".glb": "model/gltf-binary",
    ".png": "image/png",
    ".css": "text/css",
    ".svg": "image/svg+xml",
}


class Handler(BaseHTTPRequestHandler):
    session = None
    lock = threading.Lock()

    def send(self, data, kind, status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",
                                            f"localhost:{self.server.server_port}")

    def do_GET(self):
        if not self.allowed():
            return self.send(b"Forbidden", "text/plain", 403)
        path = self.path.split("?")[0]
        if path == "/":
            target = ASSETS / "index.html"
        elif path.startswith("/vendor/"):
            target = (ASSETS / path.lstrip("/").replace("/", os.sep)).resolve()
            if ASSETS.resolve() not in target.parents:
                return self.send(b"Forbidden", "text/plain", 403)
        elif path.startswith("/model/"):
            target = (ASSETS / path[len("/model/"):].replace("/", os.sep)).resolve()
            if ASSETS.resolve() not in target.parents:
                return self.send(b"Forbidden", "text/plain", 403)
        elif path == "/frame.png":
            try:
                data = preview.ppm_png(self.session.frame.read_bytes())
            except Exception:
                return self.send(b"Frame unavailable", "text/plain", 503)
            return self.send(data, "image/png")
        elif path == "/api/state":
            try:
                with self.lock:
                    state = self.session.command("status")
                return self.send(json.dumps(state).encode(), "application/json")
            except Exception as exc:
                return self.send(json.dumps({"error": str(exc)}).encode(), "application/json", 503)
        else:
            return self.send(b"Not found", "text/plain", 404)
        try:
            data = target.read_bytes()
        except OSError:
            return self.send(b"Not found", "text/plain", 404)
        kind = MIME.get(target.suffix.lower(), "application/octet-stream")
        return self.send(data, kind)

    def do_POST(self):
        origin = self.headers.get("Origin")
        expected = {f"http://127.0.0.1:{self.server.server_port}",
                    f"http://localhost:{self.server.server_port}"}
        if not self.allowed() or (origin and origin not in expected):
            return self.send(b"Forbidden", "text/plain", 403)
        if self.path.split("?")[0] != "/api/command" or self.headers.get("Content-Type") != "application/json":
            return self.send(b"Invalid request", "text/plain", 400)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 4096:
                raise ValueError("Request too large")
            data = json.loads(self.rfile.read(n))
            if not isinstance(data.get("command"), str):
                raise ValueError("No command")
            with self.lock:
                state = self.session.command(data["command"])
            self.send(json.dumps(state).encode(), "application/json")
        except Exception as exc:
            self.send(json.dumps({"command_status": "INVALID", "error": str(exc)}).encode(),
                      "application/json", 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--resolution", default="854x480",
                        choices=["800x480", "854x480", "1024x600", "1280x720"])
    parser.add_argument("--session-dir", default=str(F / "model3d-session"))
    args = parser.parse_args()
    os.environ.setdefault("POPCALC_SESSION_DIR", args.session_dir)
    # The session directory may live on a slow/exFAT workspace drive. Keep the
    # scratch framebuffer on the OS temp drive so key/command latency stays low;
    # the authoritative native journal/session still uses --session-dir.
    frame_dir = Path(tempfile.gettempdir()) / f"popcalc-model3d-frames-{args.port}"
    frame_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("POPCALC_FRAME_DIR", str(frame_dir))
    width, height = map(int, args.resolution.split("x"))
    Handler.session = preview.Session(width, height)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"pop!calc 3D model preview: http://127.0.0.1:{server.server_port} "
          f"(live firmware framebuffer in the model; no device testing)", flush=True)
    try:
        server.serve_forever()
    finally:
        Handler.session.process.terminate()
        server.server_close()
