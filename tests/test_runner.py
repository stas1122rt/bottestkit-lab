import copy
import threading
import unittest
from http.server import HTTPServer
from bottestkit.demo import DemoBot
from bottestkit.fixtures import scenario
from bottestkit.runner import Response, run, require_local_url, send_local, validate_scenario
from examples.local_webhook import Handler, bot

class RunnerTests(unittest.TestCase):
    def test_telegram_demo(self):
        report = run(scenario("telegram"), DemoBot())
        self.assertEqual((report["passed"], report["failed"]), (7, 0))

    def test_max_demo(self):
        report = run(scenario("max"), DemoBot())
        self.assertEqual((report["passed"], report["failed"]), (7, 0))

    def test_duplicate_callback_payload(self):
        steps = scenario("telegram")["steps"]
        self.assertEqual(steps[1]["payload"], steps[2]["payload"])
        self.assertNotEqual(steps[3]["payload"]["update_id"], steps[4]["payload"]["update_id"])
        self.assertEqual(steps[3]["payload"]["callback_query"], steps[4]["payload"]["callback_query"])

    def test_custom_demo(self):
        report = run(scenario("custom"), DemoBot())
        self.assertEqual((report["passed"], report["failed"]), (5, 0))

    def test_failure_detected(self):
        doc = scenario("telegram")
        report = run(doc, lambda p: Response(500, {}))
        self.assertEqual(report["failed"], len(doc["steps"]))

    def test_strict_boolean(self):
        doc = {"version": 1, "platform": "custom", "steps": [{"name": "check", "payload": {},
               "expect": {"json": {"count": 1}}}]}
        self.assertEqual(run(doc, lambda p: Response(200, {"count": True}))["failed"], 1)

    def test_nested_assertion(self):
        doc = {"version": 1, "platform": "custom", "steps": [{"name": "check", "payload": {},
               "expect": {"json": {"items.0.id": "test"}}}]}
        self.assertEqual(run(doc, lambda p: Response(200, {"items": [{"id": "test"}]}))["passed"], 1)

    def test_invalid_scenario(self):
        doc = scenario("max")
        doc["steps"][0]["expect"]["status"] = "200"
        with self.assertRaises(ValueError):
            validate_scenario(doc)

    def test_remote_urls_rejected(self):
        for url in ("https://api.telegram.org", "http://192.168.0.1", "http://localhost.evil.test",
                    "http://user:pass@localhost", "http://localhost/?token=test", "http://localhost/#a"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                require_local_url(url)

    def test_fixture_copies(self):
        a = scenario("max")
        a["steps"][0]["payload"]["user"]["first_name"] = "changed"
        self.assertEqual(scenario("max")["steps"][0]["payload"]["user"]["first_name"], "Test User")

    def test_transport_error(self):
        def bad(p):
            raise TimeoutError("secret not reported")
        result = run(scenario("max"), bad)
        self.assertEqual(result["failed"], 7)
        self.assertNotIn("secret", str(result))

    def test_real_loopback_http(self):
        bot.messages.clear()
        bot.events.clear()
        bot.callbacks.clear()
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/webhook"
                report = run(scenario("telegram"), lambda p: send_local(url, p))
                self.assertEqual(report["failed"], 0)
                self.assertEqual(report["passed"], 7)
            finally:
                server.shutdown()
                worker.join()

if __name__ == "__main__":
    unittest.main()
