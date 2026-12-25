# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}]}` returns the lines and the total,
in whole cents, including a discount (zero without a code). Optional code `SAVE10` takes 10% off the cart,
rounded to the nearest cent with halves rounded up. Discounted line amounts add up to the total; fractional
discount cents go to lines with the largest remainders, with ties resolved in cart order. An unknown item or
code is refused with a 422.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service.
