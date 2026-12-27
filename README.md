# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents. An optional `code` of `SAVE10` takes 10% off the cart, rounded to the nearest cent with halves rounded up.
The reply includes `discount` (zero without a code) and the discounted `total`. Line amounts include their share of the discount and sum to the total; rounding is allocated in input order using the cumulative cart discount. An unknown item or code is refused with a 422.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
