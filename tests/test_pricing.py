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

    def test_save10_rounds_half_up(self):
        reply = quote([{"sku": "mug", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (125, 1125))
        reply = quote([{"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (181, 1624))
        reply = quote([{"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (33, 300))
        self.assertEqual(quote([], "SAVE10")["discount"], 0)

    def test_save10_allocates_cart_discount_across_lines(self):
        items = [{"sku": "sticker", "qty": 1}] * 3
        reply = quote(items, "SAVE10")
        self.assertEqual(reply["discount"], 100)
        self.assertEqual([line["amount"] for line in reply["lines"]], [299, 300, 300])
        self.assertEqual(sum(line["amount"] for line in reply["lines"]), reply["total"])
        self.assertEqual(reply["total"], 899)

        reply = quote([{"sku": "sticker", "qty": 1}, {"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [300, 1624])
        self.assertEqual(sum(line["amount"] for line in reply["lines"]), reply["total"])
        self.assertEqual((reply["discount"], reply["total"]), (214, 1924))

    def test_unknown_code_is_refused(self):
        for code in ("save10", "", "OTHER"):
            with self.subTest(code=code), self.assertRaises(PricingError):
                quote([], code)

    def test_unknown_item_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "boat", "qty": 1}])

    def test_quantity_must_be_positive(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 0}])


class PricingHTTPTest(unittest.TestCase):
    def test_code_is_passed_to_pricing_and_unknown_code_is_refused(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        conn = HTTPConnection("127.0.0.1", server.server_port)
        self.addCleanup(conn.close)
        for code, expected_status, expected in (
            ("SAVE10", 200, {"lines": [{"sku": "poster", "qty": 1, "amount": 1624}], "discount": 181, "total": 1624}),
            ("BAD", 422, {"error": "unknown code: BAD"}),
        ):
            conn.request("POST", "/", json.dumps({"items": [{"sku": "poster", "qty": 1}], "code": code}))
            response = conn.getresponse()
            self.assertEqual(response.status, expected_status)
            self.assertEqual(json.loads(response.read()), expected)


if __name__ == "__main__":
    unittest.main()
