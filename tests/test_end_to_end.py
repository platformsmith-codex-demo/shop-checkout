"""Runs the checkout service against real replies recorded from shop-pricing (pricing_replies.json)."""
import json
import pathlib
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checkout import Shop, handler, pricing_client

RECORDED = json.loads(pathlib.Path(__file__).with_name("pricing_replies.json").read_text())


class RecordedPricing(BaseHTTPRequestHandler):
    def do_POST(self):
        asked = {k: v for k, v in json.loads(self.rfile.read(int(self.headers["Content-Length"]))).items() if v is not None}
        found = next((r for r in RECORDED if r["request"] == asked), None)
        status, reply = (found["status"], found["reply"]) if found else (500, {"error": f"no recorded reply for {asked}"})
        data = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def serve(handler_class):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_class)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def post(url, body):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), method="POST"), timeout=5) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        with e:
            return e.code, json.load(e)


class EndToEndTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pricing, pricing_url = serve(RecordedPricing)
        cls.checkout, cls.url = serve(handler(Shop(pricing_client(pricing_url))))

    @classmethod
    def tearDownClass(cls):
        for server in (cls.checkout, cls.pricing):
            server.shutdown()
            server.server_close()

    def test_every_recorded_reply(self):
        for recorded in RECORDED:
            with self.subTest(request=recorded["request"]):
                status, order = post(self.url + "/orders", recorded["request"])
                if recorded["status"] != 200:
                    self.assertEqual(status, 422)
                    continue
                self.assertEqual(status, 201)
                self.assertEqual(order["paid"], recorded["reply"]["total"])
                self.assertEqual(order["discount"], recorded["reply"].get("discount", 0))
                refunds = [post(self.url + "/refunds", {"order": order["id"], "line": i})[1]["refund"]
                           for i in range(len(order["lines"]))]
                self.assertEqual(sum(refunds), order["paid"], "refunding every line must pay back what was paid")


if __name__ == "__main__":
    unittest.main()
