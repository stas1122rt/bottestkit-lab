"""Example test endpoint on loopback only. No platform credentials or outbound calls."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from bottestkit.demo import DemoBot

bot = DemoBot()

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/webhook":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1_048_576:
                raise ValueError("invalid size")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError("expected object")
            result = bot(payload)
            body = json.dumps(result.body).encode()
        except (ValueError, TypeError, AttributeError):
            self.send_error(400)
            return
        self.send_response(result.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    print("Synthetic webhook: http://127.0.0.1:8765/webhook", flush=True)
    with HTTPServer(("127.0.0.1", 8765), Handler) as server:
        server.serve_forever()
