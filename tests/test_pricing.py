import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from pricing import Handler, PricingError, quote


class PricingTest(unittest.TestCase):
    def test_cart(self):
        reply = quote([{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}])
        self.assertEqual([line["amount"] for line in reply["lines"]], [999, 2199])
        self.assertEqual(reply["total"], 3198)
        self.assertEqual(reply["discount"], 0)

    def test_save10_rounds_half_up_on_cart_total(self):
        self.assertEqual(quote([{"sku": "poster", "qty": 1}], "SAVE10")["discount"], 181)
        self.assertEqual(quote([{"sku": "sticker", "qty": 1}], "SAVE10")["discount"], 33)
        reply = quote([{"sku": "sticker", "qty": 3}, {"sku": "tshirt", "qty": 1}], "SAVE10")
        self.assertEqual((reply["discount"], reply["total"]), (320, 2878))
        self.assertEqual([line["amount"] for line in reply["lines"]], [899, 1979])
        self.assertEqual(quote([], "SAVE10")["total"], 0)

    def test_discount_allocates_cents_and_breaks_ties_by_line_order(self):
        reply = quote([{"sku": "poster", "qty": 1}, {"sku": "poster", "qty": 1}], "SAVE10")
        self.assertEqual([line["amount"] for line in reply["lines"]], [1624, 1625])
        self.assertEqual(sum(line["amount"] for line in reply["lines"]), reply["total"])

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
        req = Request(f"http://127.0.0.1:{self.server.server_port}/", data=json.dumps(body).encode(), method="POST")
        try:
            response = urlopen(req)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def test_code_and_no_code(self):
        items = [{"sku": "poster", "qty": 1}]
        status, reply = self.post({"items": items, "code": "SAVE10"})
        self.assertEqual((status, reply["discount"], reply["total"]), (200, 181, 1624))
        self.assertEqual(reply["lines"][0]["amount"], 1624)
        status, reply = self.post({"items": items})
        self.assertEqual((status, reply["discount"], reply["total"]), (200, 0, 1805))

    def test_unknown_code(self):
        self.assertEqual(self.post({"items": [], "code": "OTHER"}), (422, {"error": "unknown code: OTHER"}))


if __name__ == "__main__":
    unittest.main()
