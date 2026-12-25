# shop-pricing

Prices a cart for the demo shop. `POST /` with `{"items": [{"sku", "qty"}], "code"}` returns the lines,
subtotal, discount and total, in whole cents.

    python3 pricing.py 7001        # run it
    python3 -m unittest discover   # test it

`shop-checkout` calls this service. A change to the reply has to work there too.
