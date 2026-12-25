"""Pricing service for the demo shop. All money is in whole cents."""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PRICES = {"mug": 1250, "sticker": 333, "tshirt": 2199, "poster": 1805}

# Every discount code the shop accepts: a fixed amount in cents or a percentage.
CODES = {"WELCOME5": {"off": 500}, "SAVE10": {"percent": 10}}


class PricingError(ValueError):
    pass


def spread(discount, amounts):
    """Share a cart discount across the lines so that no cent is lost or invented."""
    total = sum(amounts)
    if not total:
        return [0] * len(amounts)
    shares = [discount * a // total for a in amounts]
    by_remainder = sorted(range(len(amounts)), key=lambda i: -(discount * amounts[i] % total))
    for i in by_remainder[: discount - sum(shares)]:
        shares[i] += 1
    return shares


def quote(items, code=None):
    amounts = []
    for item in items:
        if item["sku"] not in PRICES:
            raise PricingError(f"unknown item: {item['sku']}")
        if item["qty"] < 1:
            raise PricingError("quantity must be at least 1")
        amounts.append(PRICES[item["sku"]] * item["qty"])
    subtotal = sum(amounts)
    discount = 0
    if code is not None:
        if code not in CODES:
            raise PricingError(f"unknown code: {code}")
        offer = CODES[code]
        discount = min(offer["off"], subtotal) if "off" in offer else (subtotal * offer["percent"] + 50) // 100
    shares = spread(discount, amounts)
    lines = [{**item, "amount": a - s} for item, a, s in zip(items, amounts, shares)]
    return {"lines": lines, "subtotal": subtotal, "discount": discount, "total": subtotal - discount}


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
