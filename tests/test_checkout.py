import unittest

from checkout import CheckoutError, Shop


def fake_quote(cart):
    lines = [{**i, "amount": 100 * i["qty"]} for i in cart["items"]]
    return {"lines": lines, "total": sum(line["amount"] for line in lines), "discount": 0}


class CheckoutTest(unittest.TestCase):
    def test_place_order(self):
        order = Shop(fake_quote).place([{"sku": "mug", "qty": 2}])
        self.assertEqual(order["paid"], 200)
        self.assertEqual(order["discount"], 0)

    def test_code_is_forwarded(self):
        def get_quote(cart):
            self.assertEqual(cart["code"], "SAVE10")
            return {"lines": [], "total": 90, "discount": 10}

        self.assertEqual(Shop(get_quote).place([], "SAVE10")["discount"], 10)

    def test_failed_quote_creates_no_order(self):
        def reject(cart):
            raise CheckoutError("unknown code")

        shop = Shop(reject)
        with self.assertRaises(CheckoutError):
            shop.place([], "NOPE")
        self.assertEqual(shop.orders, {})

    def test_a_line_is_refunded_once(self):
        shop = Shop(fake_quote)
        order = shop.place([{"sku": "mug", "qty": 1}])
        self.assertEqual(shop.refund(order["id"], 0), {"refund": 100})
        with self.assertRaises(CheckoutError):
            shop.refund(order["id"], 0)


if __name__ == "__main__":
    unittest.main()
