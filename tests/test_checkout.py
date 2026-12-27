import unittest

from checkout import CheckoutError, Shop


def fake_quote(cart):
    lines = [{**i, "amount": 100 * i["qty"]} for i in cart["items"]]
    return {"lines": lines, "total": sum(line["amount"] for line in lines)}


class CheckoutTest(unittest.TestCase):
    def test_place_order(self):
        order = Shop(fake_quote).place([{"sku": "mug", "qty": 2}])
        self.assertEqual(order["paid"], 200)

    def test_code_is_forwarded_and_discount_is_shown(self):
        carts = []

        def quote(cart):
            carts.append(cart)
            return {"lines": [{"sku": "mug", "qty": 1, "amount": 90}],
                    "total": 90, "discount": 10}

        shop = Shop(quote)
        order = shop.place([{"sku": "mug", "qty": 1}], "SAVE10")
        self.assertEqual(carts, [{"items": [{"sku": "mug", "qty": 1}], "code": "SAVE10"}])
        self.assertEqual((order["paid"], order["discount"]), (90, 10))
        self.assertEqual(shop.refund(order["id"], 0), {"refund": 90})

    def test_refused_code_does_not_create_an_order(self):
        def quote(cart):
            raise CheckoutError("unknown code")

        shop = Shop(quote)
        with self.assertRaises(CheckoutError):
            shop.place([{"sku": "mug", "qty": 1}], "BAD")
        self.assertEqual(shop.orders, {})
        self.assertEqual(next(shop.ids), 1)

    def test_a_line_is_refunded_once(self):
        shop = Shop(fake_quote)
        order = shop.place([{"sku": "mug", "qty": 1}])
        self.assertEqual(shop.refund(order["id"], 0), {"refund": 100})
        with self.assertRaises(CheckoutError):
            shop.refund(order["id"], 0)


if __name__ == "__main__":
    unittest.main()
