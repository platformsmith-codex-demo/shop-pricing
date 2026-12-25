# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents, including a `discount` (zero without a code). An optional `code` of `SAVE10` takes 10% off the cart, rounded half up to the nearest cent. Unknown items and codes are refused with a 422.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
