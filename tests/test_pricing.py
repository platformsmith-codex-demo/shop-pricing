import unittest

from pricing import PricingError, quote


class PricingTest(unittest.TestCase):
    def test_cart(self):
        reply = quote([{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}])
        self.assertEqual([line["amount"] for line in reply["lines"]], [999, 2199])
        self.assertEqual(reply["total"], 3198)

    def test_unknown_item_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "boat", "qty": 1}])

    def test_quantity_must_be_positive(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 0}])


if __name__ == "__main__":
    unittest.main()
