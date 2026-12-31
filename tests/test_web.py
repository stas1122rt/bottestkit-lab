import http.client
from http.server import HTTPServer
import json
import threading
import unittest
from bottestkit.web import LabHandler
from bottestkit.fixtures import scenario

class LabTests(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), LabHandler)
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
        self.port = self.server.server_port
        self.host = f"127.0.0.1:{self.port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join()

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def run_lab(self, data, origin=None):
        return self.request("POST", "/api/run", json.dumps(data), {
            "Content-Type": "application/json", "X-BotTestKit-Lab": "1",
            "Origin": origin or f"http://{self.host}"})

    def test_assets_and_template(self):
        status, body = self.request("GET", "/")
        self.assertEqual(status, 200); self.assertIn(b"BotTestKit", body)
        self.assertEqual(self.request("GET", "/app.js")[0], 200)
        self.assertEqual(self.request("GET", "/style.css")[0], 200)
        status, body = self.request("GET", "/api/scenario/custom")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["platform"], "custom")

    def test_run_three_scenarios(self):
        for name, count in (("telegram", 7), ("max", 7), ("custom", 5)):
            status, body = self.run_lab({"mode": "demo", "scenario": scenario(name)})
            self.assertEqual(status, 200); self.assertEqual(json.loads(body)["passed"], count)
            self.assertEqual(json.loads(body)["failed"], 0)

    def test_cross_origin_denied(self):
        self.assertEqual(self.run_lab({"mode":"demo", "scenario":scenario("max")},
                                     origin="http://example.test")[0], 403)

    def test_remote_and_self_denied(self):
        for url in ("http://example.test", f"http://{self.host}/api/run"):
            status, _ = self.run_lab({"mode":"local", "url":url, "scenario":scenario("max")})
            self.assertEqual(status, 400)

    def test_invalid_scenario(self):
        status, _ = self.run_lab({"mode":"demo","scenario":{}})
        self.assertEqual(status, 400)

    def test_bad_host(self):
        self.assertEqual(self.request("GET", "/", headers={"Host":"example.test"})[0],403)
