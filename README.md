# shop-checkout

Takes orders and refunds for the demo shop. It asks `shop-pricing` for the price of a cart.

- Every amount comes from `shop-pricing`. This service never works out a price or a discount.
- `POST /orders` accepts an optional `code`; the order includes the discount returned by pricing. An unknown code
  is rejected without creating an order.
- Customers return items one line at a time. A refund pays back that line's amount, and refunding every line pays
  back exactly what the customer paid.

`tests/pricing_replies.json` holds real replies from `shop-pricing`. The end-to-end test runs this service against
every one of them.

    python3 checkout.py 7002 http://127.0.0.1:7001   # run it, with shop-pricing on 7001
    python3 -m unittest discover                     # test it
