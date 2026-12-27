"""Checkout service for the demo shop. It asks shop-pricing for prices and keeps the orders."""
import itertools
import json
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class CheckoutError(ValueError):
    pass


class Shop:
    def __init__(self, get_quote):
        self.get_quote = get_quote
        self.orders = {}
        self.ids = itertools.count(1)

    def place(self, items, code=None):
        cart = {"items": items}
        if code is not None:
            cart["code"] = code
        quote = self.get_quote(cart)
        order = {"id": next(self.ids), "lines": quote["lines"], "paid": quote["total"],
                 "discount": quote.get("discount", 0), "refunded": []}
        self.orders[order["id"]] = order
        return order

    def refund(self, order_id, line):
        """Refund one line. Refunding every line must give back exactly what was paid."""
        order = self.orders.get(order_id)
        if not order or not 0 <= line < len(order["lines"]) or line in order["refunded"]:
            raise CheckoutError("nothing to refund")
        order["refunded"].append(line)
        return {"refund": order["lines"][line]["amount"]}


def pricing_client(url):
    def get_quote(cart):
        req = urllib.request.Request(url, json.dumps(cart).encode(), method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            with e:
                raise CheckoutError(json.load(e)["error"]) from None
    return get_quote


def handler(shop):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            try:
                if self.path == "/orders":
                    status, out = 201, shop.place(body["items"], body.get("code"))
                elif self.path == "/refunds":
                    status, out = 200, shop.refund(body["order"], body["line"])
                else:
                    status, out = 404, {"error": "not found"}
            except CheckoutError as e:
                status, out = 422, {"error": str(e)}
            data = json.dumps(out).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass
    return Handler


if __name__ == "__main__":
    port, pricing_url = int(sys.argv[1]), sys.argv[2]
    ThreadingHTTPServer(("127.0.0.1", port), handler(Shop(pricing_client(pricing_url)))).serve_forever()
