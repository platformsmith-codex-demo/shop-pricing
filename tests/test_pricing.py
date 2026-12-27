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
        self.assertEqual(quote([{"sku": "mug", "qty": 1}], "SAVE10")["discount"], 125)
        reply = quote([{"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (181, 1624))
        reply = quote([{"sku": "sticker", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (33, 300))
        reply = quote([{"sku": "poster", "qty": 2}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (361, 3249))

    def test_unknown_code_is_refused(self):
        for code in ("", "save10", "OTHER"):
            with self.subTest(code=code), self.assertRaises(PricingError):
                quote([], code)

    def test_discounted_lines_sum_to_total(self):
        cases = [
            ([{"sku": "poster", "qty": 1}], [1624], 181),
            ([{"sku": "sticker", "qty": 1}], [300], 33),
            ([{"sku": "poster", "qty": 2}], [3249], 361),
            ([{"sku": "poster", "qty": 1}, {"sku": "poster", "qty": 1}], [1624, 1625], 361),
            ([{"sku": "poster", "qty": 1}, {"sku": "sticker", "qty": 1}], [1624, 300], 214),
            ([], [], 0),
        ]
        for items, amounts, discount in cases:
            with self.subTest(items=items):
                reply = quote(items, "SAVE10")
                self.assertEqual([line["amount"] for line in reply["lines"]], amounts)
                self.assertEqual(reply["discount"], discount)
                self.assertEqual(sum(amounts), reply["total"])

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
            for code, status, expected in ((None, 200, (0, 1805)),
                                            ("SAVE10", 200, (181, 1624)),
                                            ("OTHER", 422, None)):
                body = {"items": [{"sku": "poster", "qty": 1}]}
                if code is not None:
                    body["code"] = code
                conn = HTTPConnection("127.0.0.1", server.server_port)
                try:
                    conn.request("POST", "/", json.dumps(body))
                    response = conn.getresponse()
                    result = json.loads(response.read())
                    self.assertEqual(response.status, status)
                    if expected is not None:
                        self.assertEqual((result["discount"], result["total"]), expected)
                        self.assertEqual(sum(line["amount"] for line in result["lines"]), result["total"])
                    else:
                        self.assertIn("error", result)
                finally:
                    conn.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
