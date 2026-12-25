# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents. An optional `code` of `SAVE10` applies a 10% discount to the cart, rounded half up to the nearest cent.
The reply includes `discount` (zero without a code) and the discounted `total`. The discount is allocated proportionally across line amounts, with fractional-cent ties resolved in line order, so line amounts sum to the total. Unknown items and codes are refused with a 422.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
