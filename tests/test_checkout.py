import unittest

from checkout import CheckoutError, Shop


def fake_quote(cart):
    lines = [{**i, "amount": 100 * i["qty"]} for i in cart["items"]]
    return {"lines": lines, "total": sum(line["amount"] for line in lines)}


class CheckoutTest(unittest.TestCase):
    def test_place_order(self):
        order = Shop(fake_quote).place([{"sku": "mug", "qty": 2}])
        self.assertEqual(order["paid"], 200)

    def test_a_line_is_refunded_once(self):
        shop = Shop(fake_quote)
        order = shop.place([{"sku": "mug", "qty": 1}])
        self.assertEqual(shop.refund(order["id"], 0), {"refund": 100})
        with self.assertRaises(CheckoutError):
            shop.refund(order["id"], 0)


if __name__ == "__main__":
    unittest.main()
