# shop-checkout

Takes orders for the demo shop. It asks `shop-pricing` for the price of a cart.
`POST /orders` accepts `items` and an optional discount `code`; the order includes the applied `discount` in cents.

    python3 checkout.py 7002 http://127.0.0.1:7001   # run it, with shop-pricing on 7001
    python3 -m unittest discover                     # test it

The end-to-end test starts both services, so clone `shop-pricing` next to this repo.
