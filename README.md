# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents, including a `discount` (zero without a code). Supply `"code": "SAVE10"` to take 10% off the cart, rounded to the nearest cent with halves rounded up. Discounts are allocated across line amounts by largest fractional remainder, with ties resolved in input order, so the lines sum to the discounted total. An unknown item or code is refused with a 422.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
