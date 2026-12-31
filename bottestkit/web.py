"""Loopback-only test lab. Python standard library, no remote access."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from .demo import DemoBot
from .fixtures import scenario
from .runner import run, send_local, require_local_url

SIZE_LIMIT = 1_048_576
ASSETS = Path(__file__).with_name("assets")

class LabHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def send_data(self, code, data, content_type="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def json_reply(self, code, obj):
        self.send_data(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def valid_host(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",
                                            f"localhost:{self.server.server_port}")

    def do_GET(self):
        if not self.valid_host():
            self.json_reply(403, {"error": "Local host required"})
            return
        assets = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                  "/style.css": ("style.css", "text/css; charset=utf-8")}
        if self.path in assets:
            name, mime = assets[self.path]
            self.send_data(200, (ASSETS / name).read_bytes(), mime)
        elif self.path.startswith("/api/scenario/"):
            try:
                self.json_reply(200, scenario(self.path.rsplit("/", 1)[-1]))
            except ValueError:
                self.json_reply(404, {"error": "Unknown scenario"})
        else:
            self.json_reply(404, {"error": "Not found"})

    def do_POST(self):
        if (not self.valid_host() or self.headers.get("Origin") != f"http://{self.headers.get('Host')}"
                or self.headers.get("X-BotTestKit-Lab") != "1"):
            self.json_reply(403, {"error": "Same-origin local requests only"})
            return
        if self.path != "/api/run":
            self.json_reply(404, {"error": "Not found"})
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= SIZE_LIMIT:
                raise ValueError("Request must be smaller than one MiB")
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError("Expected object")
            doc = data.get("scenario")
            if not isinstance(doc, dict):
                raise ValueError("Expected scenario object")
            # UI runs are bounded, so an unavailable local server cannot stall the lab indefinitely.
            if not isinstance(doc.get("steps"), list) or not 1 <= len(doc["steps"]) <= 25:
                raise ValueError("Lab supports 1–25 steps per run; use CLI for longer scenarios")
            mode = data.get("mode")
            if mode == "demo":
                transport = DemoBot()
            elif mode == "local":
                url = data.get("url")
                if not isinstance(url, str):
                    raise ValueError("Enter a localhost URL")
                parsed = require_local_url(url)
                if parsed.port == self.server.server_port:
                    raise ValueError("Choose a test endpoint outside the lab's own port")
                transport = lambda payload: send_local(url, payload, 1.0)
            else:
                raise ValueError("Choose demo or local mode")
            self.json_reply(200, run(doc, transport))
        except (ValueError, TypeError, UnicodeError) as error:
            self.json_reply(400, {"error": str(error)})

def launch(port):
    if not 1024 <= port <= 65535:
        raise ValueError("Choose a port from 1024 to 65535")
    with HTTPServer(("127.0.0.1", port), LabHandler) as server:
        print(f"BotTestKit Lab: http://127.0.0.1:{port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
