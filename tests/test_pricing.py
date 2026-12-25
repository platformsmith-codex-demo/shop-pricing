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

    def test_discount_rounds_half_up_on_cart_total(self):
        self.assertEqual(quote([{"sku": "mug", "qty": 1}], "SAVE10")["discount"], 125)
        reply = quote([{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (320, 2878))
        self.assertEqual([line["amount"] for line in reply["lines"]], [899, 1979])
        self.assertEqual(quote([{"sku": "sticker", "qty": 1}], "SAVE10")["discount"], 33)

    def test_discount_allocation_rounds_cart_and_breaks_ties_in_line_order(self):
        reply = quote([{"sku": "sticker", "qty": 1}] * 2, "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [299, 300])
        self.assertEqual((reply["discount"], reply["total"]), (67, 599))
        self.assertEqual(quote([], "SAVE10"), {"lines": [], "discount": 0, "total": 0})

    def test_unknown_code_is_refused(self):
        with self.assertRaises(PricingError):
            quote([], "save10")

    def test_unknown_item_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "boat", "qty": 1}])

    def test_quantity_must_be_positive(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 0}])

    def test_http_codes(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            for code, expected_status, expected in [
                ("SAVE10", 200, {"lines": [{"sku": "mug", "qty": 1, "amount": 1125}], "discount": 125, "total": 1125}),
                ("BAD", 422, {"error": "unknown code: BAD"}),
            ]:
                conn = HTTPConnection(*server.server_address)
                conn.request("POST", "/", json.dumps({"items": [{"sku": "mug", "qty": 1}], "code": code}))
                response = conn.getresponse()
                self.assertEqual(response.status, expected_status)
                self.assertEqual(json.loads(response.read()), expected)
                conn.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
