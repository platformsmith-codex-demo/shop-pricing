# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents, including a `discount` (zero without a code). Supply `"code": "SAVE10"` for 10% off the cart, rounded to the nearest cent with halves rounded up. Discounts are allocated across line amounts by largest remainder, with ties resolved in request order, so line amounts sum to the total. Unknown items and discount codes are refused with a 422.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
