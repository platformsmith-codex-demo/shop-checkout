import unittest

from checkout import CheckoutError, Shop


def fake_quote(cart):
    lines = [{**i, "amount": 100 * i["qty"]} for i in cart["items"]]
    return {"lines": lines, "total": sum(line["amount"] for line in lines)}


class CheckoutTest(unittest.TestCase):
    def test_place_order(self):
        order = Shop(fake_quote).place([{"sku": "mug", "qty": 2}])
        self.assertEqual(order["paid"], 200)
        self.assertEqual(order["discount"], 0)

    def test_discount_code_is_sent_to_pricing(self):
        def quote(cart):
            self.assertEqual(cart, {"items": [{"sku": "mug", "qty": 2}], "code": "SAVE10"})
            return {"lines": [{"sku": "mug", "qty": 2, "amount": 180}],
                    "discount": 20, "total": 180}

        order = Shop(quote).place([{"sku": "mug", "qty": 2}], "SAVE10")
        self.assertEqual((order["discount"], order["paid"]), (20, 180))

    def test_rejected_code_does_not_create_order(self):
        def reject(cart):
            raise CheckoutError("unknown code")

        shop = Shop(reject)
        with self.assertRaises(CheckoutError):
            shop.place([{"sku": "mug", "qty": 1}], "BAD")
        self.assertEqual(shop.orders, {})

    def test_a_line_is_refunded_once(self):
        shop = Shop(fake_quote)
        order = shop.place([{"sku": "mug", "qty": 1}])
        self.assertEqual(shop.refund(order["id"], 0), {"refund": 100})
        with self.assertRaises(CheckoutError):
            shop.refund(order["id"], 0)


if __name__ == "__main__":
    unittest.main()
