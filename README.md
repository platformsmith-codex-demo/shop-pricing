# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents, including `discount` (zero without a code). The optional `code` field accepts `SAVE10`,
which takes 10% off the cart total, rounded half up to the nearest cent. An unknown item or code is refused with a 422.
Discounts are allocated to line amounts by largest fractional cent, with ties resolved in cart order, so line amounts sum to the total.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
