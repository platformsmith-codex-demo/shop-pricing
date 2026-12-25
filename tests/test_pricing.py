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
        self.assertEqual(reply["total"], 3198)
        self.assertEqual(reply["discount"], 0)

    def test_save10_rounds_half_up_on_cart_total(self):
        reply = quote([{"sku": "mug", "qty": 1}, {"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (158, 1425))
        reply = quote([{"sku": "mug", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (125, 1125))
        reply = quote([{"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (181, 1624))
        self.assertEqual(reply["lines"][0]["amount"], 1624)

    def test_discount_is_allocated_across_lines(self):
        reply = quote([{"sku": "sticker", "qty": 1}, {"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [300, 299])
        self.assertEqual((reply["discount"], reply["total"]), (67, 599))
        self.assertEqual(sum(line["amount"] for line in reply["lines"]), reply["total"])

    def test_unknown_code_is_refused(self):
        with self.assertRaises(PricingError):
            quote([], "NOPE")

    def test_unknown_item_is_refused(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "boat", "qty": 1}])

    def test_quantity_must_be_positive(self):
        with self.assertRaises(PricingError):
            quote([{"sku": "mug", "qty": 0}])


class PricingHTTPTest(unittest.TestCase):
    def test_code_and_rejection(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        conn = HTTPConnection("127.0.0.1", server.server_port)
        self.addCleanup(conn.close)
        for code, status, expected in [("SAVE10", 200, {"discount": 181, "total": 1624}),
                                       ("NOPE", 422, {"error": "unknown code: NOPE"})]:
            conn.request("POST", "/", json.dumps({"items": [{"sku": "poster", "qty": 1}], "code": code}))
            response = conn.getresponse()
            body = json.loads(response.read())
            self.assertEqual(response.status, status)
            for key, value in expected.items():
                self.assertEqual(body[key], value)


if __name__ == "__main__":
    unittest.main()
