import unittest
import json
import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from pricing import Handler, PricingError, quote


class PricingTest(unittest.TestCase):
    def test_cart(self):
        reply = quote([{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}])
        self.assertEqual([line["amount"] for line in reply["lines"]], [999, 2199])
        self.assertEqual(reply["total"], 3198)
        self.assertEqual(reply["discount"], 0)

    def test_save10_rounds_half_up_on_cart_total(self):
        reply = quote([{"sku": "mug", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (125, 1125))
        reply = quote([{"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (181, 1624))
        reply = quote([{"sku": "sticker", "qty": 2}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (67, 599))

    def test_unknown_code_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 1}], "OTHER")

    def test_discounted_lines_sum_to_total(self):
        reply = quote([{"sku": "poster", "qty": 1}, {"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [1624, 300])
        self.assertEqual((reply["discount"], reply["total"]), (214, 1924))

    def test_discount_allocation_breaks_ties_in_line_order(self):
        reply = quote([{"sku": "poster", "qty": 1}, {"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [1624, 1625])
        self.assertEqual(sum(line["amount"] for line in reply["lines"]), reply["total"])
        self.assertEqual(quote([], "SAVE10"), {"lines": [], "discount": 0, "total": 0})

    def test_unknown_item_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "boat", "qty": 1}])

    def test_quantity_must_be_positive(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 0}])


class PricingHTTPTest(unittest.TestCase):
    def test_codes_over_http(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        connection = HTTPConnection(*server.server_address)
        self.addCleanup(connection.close)
        for code, expected_status, expected in [
            ("SAVE10", 200, {"lines": [{"sku": "poster", "qty": 1, "amount": 1624}],
                             "discount": 181, "total": 1624}),
            ("INVALID", 422, {"error": "unknown code: INVALID"}),
        ]:
            with self.subTest(code=code):
                connection.request("POST", "/", json.dumps({"items": [{"sku": "poster", "qty": 1}], "code": code}))
                response = connection.getresponse()
                self.assertEqual(response.status, expected_status)
                self.assertEqual(json.loads(response.read()), expected)


if __name__ == "__main__":
    unittest.main()
