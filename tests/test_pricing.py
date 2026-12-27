import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

from pricing import Handler, PricingError, quote


class PricingTest(unittest.TestCase):
    def test_cart(self):
        reply = quote([{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}])
        self.assertEqual([line["amount"] for line in reply["lines"]], [999, 2199])
        self.assertEqual(reply["discount"], 0)
        self.assertEqual(reply["total"], 3198)

    def test_save10_rounds_half_up(self):
        reply = quote([{"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual(reply["lines"][0]["amount"], 1624)
        self.assertEqual(reply["discount"], 181)
        self.assertEqual(reply["total"], 1624)

    def test_save10_rounds_down_and_handles_empty_cart(self):
        self.assertEqual(quote([{"sku": "sticker", "qty": 1}], "SAVE10")["discount"], 33)
        self.assertEqual(quote([], "SAVE10"), {"lines": [], "discount": 0, "total": 0})

    def test_save10_allocates_discount_across_lines(self):
        reply = quote([{"sku": "poster", "qty": 1}, {"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [1624, 300])
        self.assertEqual(reply["discount"], 214)
        self.assertEqual(reply["total"], 1924)

    def test_save10_allocation_breaks_ties_in_input_order(self):
        reply = quote([{"sku": "sticker", "qty": 1}, {"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [299, 300])
        self.assertEqual(reply["discount"], 67)
        self.assertEqual(reply["total"], 599)

    def test_unknown_code_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 1}], "OTHER")

    def test_unknown_item_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "boat", "qty": 1}])

    def test_quantity_must_be_positive(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 0}])


class PricingHTTPTest(unittest.TestCase):
    def test_code_is_applied_or_refused_over_http(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            for code, status, expected in [
                ("SAVE10", 200, {"lines": [{"sku": "poster", "qty": 1, "amount": 1624}], "discount": 181, "total": 1624}),
                ("OTHER", 422, {"error": "unknown code: OTHER"}),
            ]:
                with self.subTest(code=code):
                    conn = http.client.HTTPConnection(*server.server_address)
                    conn.request("POST", "/", json.dumps({"items": [{"sku": "poster", "qty": 1}], "code": code}))
                    response = conn.getresponse()
                    self.assertEqual(response.status, status)
                    self.assertEqual(json.loads(response.read()), expected)
                    conn.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
