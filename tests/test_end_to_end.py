"""Starts both real services and buys something. Needs shop-pricing cloned next to this repo."""
import json
import pathlib
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRICING = ROOT.parent / "shop-pricing"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        with e:
            return e.code, json.load(e)


@unittest.skipUnless(PRICING.exists(), "shop-pricing is not cloned next to this repo")
class EndToEndTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pricing, checkout = free_port(), free_port()
        cls.url = f"http://127.0.0.1:{checkout}"
        cls.services = [
            subprocess.Popen([sys.executable, PRICING / "pricing.py", str(pricing)]),
            subprocess.Popen([sys.executable, ROOT / "checkout.py", str(checkout), f"http://127.0.0.1:{pricing}"]),
        ]
        for port in (pricing, checkout):
            for _ in range(100):
                with socket.socket() as s:
                    if s.connect_ex(("127.0.0.1", port)) == 0:
                        break
                time.sleep(0.05)

    @classmethod
    def tearDownClass(cls):
        for p in cls.services:
            p.terminate()
            p.wait()

    def test_buy_and_refund_everything(self):
        cart = [{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}]
        status, order = post(self.url + "/orders", {"items": cart, "code": "SAVE10"})
        self.assertEqual(status, 201)
        self.assertEqual(order["discount"], 320)
        self.assertEqual(order["paid"], 2878)
        responses = [post(self.url + "/refunds", {"order": order["id"], "line": i}) for i in range(len(cart))]
        self.assertTrue(all(status == 200 for status, _ in responses))
        refunds = [body["refund"] for _, body in responses]
        self.assertEqual(sum(refunds), order["paid"])

    def test_unknown_code_does_not_create_order(self):
        cart = [{"sku": "mug", "qty": 1}]
        status, order = post(self.url + "/orders", {"items": cart})
        self.assertEqual(status, 201)
        self.assertEqual(post(self.url + "/orders", {"items": cart, "code": "NOPE"})[0], 422)
        status, next_order = post(self.url + "/orders", {"items": cart})
        self.assertEqual(status, 201)
        self.assertEqual(next_order["id"], order["id"] + 1)

    def test_unknown_item_is_refused(self):
        self.assertEqual(post(self.url + "/orders", {"items": [{"sku": "boat", "qty": 1}]})[0], 422)


if __name__ == "__main__":
    unittest.main()
