# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents, including `discount` (zero without a code). The optional `code` `SAVE10` takes 10% off the cart, rounded half up to the nearest cent. Discounts are allocated proportionally to line amounts, with remaining cents assigned by largest fractional share and ties resolved by line order; line amounts add up to the total. An unknown item or code is refused with a 422.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
