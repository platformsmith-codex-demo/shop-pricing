"""Pricing service for the demo shop. All money is in whole cents."""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PRICES = {"mug": 1250, "sticker": 333, "tshirt": 2199, "poster": 1805}


class PricingError(ValueError):
    pass


def quote(items, code=None):
    if code is not None and code != "SAVE10":
        raise PricingError(f"unknown code: {code}")
    lines = []
    for item in items:
        if item["sku"] not in PRICES:
            raise PricingError(f"unknown item: {item['sku']}")
        if item["qty"] < 1:
            raise PricingError("quantity must be at least 1")
        lines.append({**item, "amount": PRICES[item["sku"]] * item["qty"]})
    subtotal = sum(line["amount"] for line in lines)
    discount = (subtotal + 5) // 10 if code == "SAVE10" else 0
    if code == "SAVE10":
        # Allocate whole-cent discounts by largest fractional remainder, with
        # original line order breaking ties, so line refunds sum to the total.
        line_discounts = [line["amount"] // 10 for line in lines]
        remaining = discount - sum(line_discounts)
        order = sorted(range(len(lines)), key=lambda i: lines[i]["amount"] % 10, reverse=True)
        for i in order[:remaining]:
            line_discounts[i] += 1
        for line, line_discount in zip(lines, line_discounts):
            line["amount"] -= line_discount
    return {"lines": lines, "discount": discount, "total": subtotal - discount}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        try:
            status, out = 200, quote(body["items"], body.get("code"))
        except PricingError as e:
            status, out = 422, {"error": str(e)}
        data = json.dumps(out).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
