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

    def test_save10_rounds_half_up_on_cart_subtotal(self):
        for items, discount, total in [
            ([{"sku": "sticker", "qty": 1}], 33, 300),
            ([{"sku": "mug", "qty": 1}], 125, 1125),
            ([{"sku": "sticker", "qty": 2}], 67, 599),
            ([], 0, 0),
        ]:
            with self.subTest(items=items):
                reply = quote(items, "SAVE10")
                self.assertEqual((reply["discount"], reply["total"]), (discount, total))

    def test_discounted_lines_sum_to_total(self):
        cases = [
            ([{"sku": "mug", "qty": 1}], [1125], 1125),
            ([{"sku": "sticker", "qty": 2}], [599], 599),
            ([{"sku": "sticker", "qty": 1}, {"sku": "sticker", "qty": 1}], [299, 300], 599),
            ([{"sku": "mug", "qty": 1}, {"sku": "sticker", "qty": 1}], [1125, 300], 1425),
        ]
        for items, amounts, total in cases:
            with self.subTest(items=items):
                reply = quote(items, "SAVE10")
                self.assertEqual([line["amount"] for line in reply["lines"]], amounts)
                self.assertEqual(sum(line["amount"] for line in reply["lines"]), total)
                self.assertEqual(reply["total"], total)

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
    def test_code_contract(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            for code, status, expected in [(None, 200, (0, 333)), ("SAVE10", 200, (33, 300)), ("NOPE", 422, None)]:
                with self.subTest(code=code):
                    body = {"items": [{"sku": "sticker", "qty": 1}]}
                    if code is not None:
                        body["code"] = code
                    conn = HTTPConnection("127.0.0.1", server.server_port)
                    try:
                        conn.request("POST", "/", json.dumps(body), {"Content-Type": "application/json"})
                        response = conn.getresponse()
                        reply = json.loads(response.read())
                        self.assertEqual(response.status, status)
                        if expected is None:
                            self.assertEqual(reply, {"error": "unknown code: NOPE"})
                        else:
                            self.assertEqual((reply["discount"], reply["total"]), expected)
                    finally:
                        conn.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
