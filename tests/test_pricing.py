import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from pricing import Handler, PricingError, quote


class PricingTest(unittest.TestCase):
    def test_cart(self):
        reply = quote([{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}])
        self.assertEqual([line["amount"] for line in reply["lines"]], [999, 2199])
        self.assertEqual(reply["discount"], 0)
        self.assertEqual(reply["total"], 3198)

    def test_save10_rounds_half_up_on_cart_total(self):
        reply = quote([{"sku": "mug", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (125, 1125))
        reply = quote([{"sku": "sticker", "qty": 5}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (167, 1498))
        reply = quote([{"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (33, 300))

    def test_discount_is_apportioned_across_lines(self):
        reply = quote([{"sku": "sticker", "qty": 5},
                       {"sku": "mug", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [1498, 1125])
        self.assertEqual((reply["discount"], reply["total"]), (292, 2623))
        self.assertEqual(sum(line["amount"] for line in reply["lines"]), reply["total"])

    def test_discount_allocation_breaks_ties_by_line_order(self):
        reply = quote([{"sku": "sticker", "qty": 1},
                       {"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [299, 300])
        self.assertEqual((reply["discount"], reply["total"]), (67, 599))

    def test_empty_cart_with_discount(self):
        self.assertEqual(quote([], "SAVE10"), {"lines": [], "discount": 0, "total": 0})

    def test_unknown_code_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 1}], "save10")

    def test_unknown_item_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "boat", "qty": 1}])

    def test_quantity_must_be_positive(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 0}])


class PricingHTTPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def post(self, body):
        conn = HTTPConnection("127.0.0.1", self.server.server_port)
        try:
            conn.request("POST", "/", json.dumps(body))
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_optional_and_unknown_codes(self):
        items = [{"sku": "sticker", "qty": 5}]
        self.assertEqual(self.post({"items": items}), (200, {
            "lines": [{"sku": "sticker", "qty": 5, "amount": 1665}],
            "discount": 0, "total": 1665}))
        self.assertEqual(self.post({"items": items, "code": "SAVE10"}), (200, {
            "lines": [{"sku": "sticker", "qty": 5, "amount": 1498}],
            "discount": 167, "total": 1498}))
        self.assertEqual(self.post({"items": items, "code": "NOPE"}),
                         (422, {"error": "unknown code: NOPE"}))


if __name__ == "__main__":
    unittest.main()
