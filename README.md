# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines, discount, and total in whole cents. Pass an optional `code` of `SAVE10` to take 10% off the cart, rounded half up to the nearest cent. The rounded cart discount is distributed across lines in proportion to their original amounts; equal fractional remainders are resolved in line order. Line amounts sum to the total. Unknown items and codes are refused with a 422.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
