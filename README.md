# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents, including the discount. The optional `code` can be `SAVE10` to take 10% off the cart,
rounded to the nearest cent with halves rounded up. An unknown item or code is refused with a 422.
Discounted line amounts sum to the total; rounding is allocated in cart order using the cumulative discount.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
