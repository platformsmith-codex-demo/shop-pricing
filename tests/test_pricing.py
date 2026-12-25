import itertools
import unittest

from pricing import CODES, PRICES, PricingError, quote

CARTS = [
    [{"sku": s, "qty": q} for s, q in zip(skus, qtys)]
    for n in (1, 2, 3)
    for skus in itertools.combinations(PRICES, n)
    for qtys in itertools.product((1, 3, 7), repeat=n)
]


class PricingTest(unittest.TestCase):
    def test_plain_cart(self):
        self.assertEqual(quote([{"sku": "mug", "qty": 2}])["total"], 2500)

    def test_welcome_code(self):
        self.assertEqual(quote([{"sku": "mug", "qty": 1}], "WELCOME5")["total"], 750)

    def test_discount_never_exceeds_the_cart(self):
        self.assertEqual(quote([{"sku": "sticker", "qty": 1}], "WELCOME5")["total"], 0)

    def test_unknown_code_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 1}], "NOPE")
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 1}], "")

    def test_save10_rounds_half_up(self):
        self.assertEqual(quote([{"sku": "mug", "qty": 1}], "SAVE10")["discount"], 125)
        self.assertEqual(quote([{"sku": "sticker", "qty": 1}], "SAVE10")["discount"], 33)
        self.assertEqual(quote([{"sku": "sticker", "qty": 5}], "SAVE10")["discount"], 167)

    def test_empty_cart_with_discount_code(self):
        for code in CODES:
            with self.subTest(code=code):
                self.assertEqual(quote([], code), {"lines": [], "subtotal": 0, "discount": 0, "total": 0})

    def test_every_code_keeps_receipts_exact(self):
        """Finance rule: for every code and every cart, the lines add up to the total."""
        for code, cart in itertools.product(CODES, CARTS):
            with self.subTest(code=code, cart=cart):
                q = quote(cart, code)
                self.assertEqual(sum(line["amount"] for line in q["lines"]), q["total"])
                self.assertEqual(q["subtotal"] - q["discount"], q["total"])
                self.assertTrue(all(type(line["amount"]) is int for line in q["lines"]))


if __name__ == "__main__":
    unittest.main()
