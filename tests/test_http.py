import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

from pricing import Handler


class PricingHTTPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def post(self, body):
        conn = http.client.HTTPConnection(*self.server.server_address)
        try:
            conn.request('POST', '/', json.dumps(body), {'Content-Type': 'application/json'})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_no_code_and_save10(self):
        items = [{'sku': 'poster', 'qty': 1}]
        status, reply = self.post({'items': items})
        self.assertEqual((status, reply['discount'], reply['total']), (200, 0, 1805))
        status, reply = self.post({'items': items, 'code': 'SAVE10'})
        self.assertEqual((status, reply['discount'], reply['total']), (200, 181, 1624))
        self.assertEqual(reply['lines'][0]['amount'], 1624)
        status, reply = self.post({'items': [{'sku': 'sticker', 'qty': 1}] * 2, 'code': 'SAVE10'})
        self.assertEqual((status, reply['discount'], reply['total']), (200, 67, 599))
        self.assertEqual([line['amount'] for line in reply['lines']], [299, 300])

    def test_unknown_code(self):
        status, reply = self.post({'items': [{'sku': 'mug', 'qty': 1}], 'code': 'OTHER'})
        self.assertEqual(status, 422)
        self.assertEqual(reply, {'error': 'unknown discount code: OTHER'})
