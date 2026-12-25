import unittest

from pricing import PricingError, quote


class PricingTest(unittest.TestCase):
    def test_cart(self):
        reply = quote([{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}])
        self.assertEqual([line["amount"] for line in reply["lines"]], [999, 2199])
        self.assertEqual(reply["discount"], 0)
        self.assertEqual(reply["total"], 3198)

    def test_save10_rounds_half_up(self):
        reply = quote([{"sku": "mug", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (125, 1125))
        reply = quote([{"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (181, 1624))
        reply = quote([{"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (33, 300))

    def test_unknown_code_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 1}], "OTHER")

    def test_unknown_item_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "boat", "qty": 1}])

    def test_quantity_must_be_positive(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 0}])


if __name__ == "__main__":
    unittest.main()
