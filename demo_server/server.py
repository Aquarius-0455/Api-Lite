# -*- coding: utf-8 -*-
"""
Local demo backend for the API test framework.

It simulates:
- token authentication
- Product create/list/detail/update/delete
- JSON body, query params, path params, and Authorization header handling
"""

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


HOST = "127.0.0.1"
PORT = 8000
VALID_USERNAME = "demo"
VALID_PASSWORD = "demo"
VALID_TOKEN = "demo-token"

PRODUCTS = {}
NEXT_ID = 1


def make_response(code=200, message="success", data=None):
    return {
        "code": code,
        "message": message,
        "data": data,
    }


def next_product_id():
    global NEXT_ID
    product_id = f"P{NEXT_ID:06d}"
    NEXT_ID += 1
    return product_id


def first_query_value(query, name, default=None):
    values = query.get(name)
    if not values:
        return default
    return values[0]


class DemoRequestHandler(BaseHTTPRequestHandler):
    server_version = "DemoProductServer/1.0"

    def do_OPTIONS(self):
        self._send_json(make_response(data={}))

    def do_POST(self):
        if self.path == "/api/demo/auth/token":
            self._handle_token()
            return

        if self.path == "/api/demo/products":
            if not self._require_auth():
                return
            self._handle_create_product()
            return

        self._send_not_found()

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/":
            self._handle_index()
            return

        if parsed.path == "/api/demo/health":
            self._send_json(make_response(data={
                "status": "ok",
                "service": "local-product-demo",
            }))
            return

        if parsed.path == "/api/demo/products":
            if not self._require_auth():
                return
            self._handle_list_products(parse_qs(parsed.query))
            return

        product_id = self._match_product_id(parsed.path)
        if product_id:
            if not self._require_auth():
                return
            self._handle_detail_product(product_id)
            return

        self._send_not_found()

    def do_PUT(self):
        parsed = urlparse(self.path)
        product_id = self._match_product_id(parsed.path)
        if product_id:
            if not self._require_auth():
                return
            self._handle_update_product(product_id)
            return

        self._send_not_found()

    def do_DELETE(self):
        parsed = urlparse(self.path)
        product_id = self._match_product_id(parsed.path)
        if product_id:
            if not self._require_auth():
                return
            self._handle_delete_product(product_id)
            return

        self._send_not_found()

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} - {fmt % args}")

    def _handle_index(self):
        self._send_json(make_response(data={
            "service": "local-product-demo",
            "health": "GET /api/demo/health",
            "auth": "POST /api/demo/auth/token",
            "products": [
                "POST /api/demo/products",
                "GET /api/demo/products",
                "GET /api/demo/products/{product_id}",
                "PUT /api/demo/products/{product_id}",
                "DELETE /api/demo/products/{product_id}",
            ],
            "demo_account": {
                "username": VALID_USERNAME,
                "password": VALID_PASSWORD,
            },
        }))

    def _handle_token(self):
        body = self._read_json()
        username = body.get("username")
        password = body.get("password")

        if username != VALID_USERNAME or password != VALID_PASSWORD:
            self._send_json(make_response(401, "invalid username or password", None), status=401)
            return

        self._send_json(make_response(data={
            "token_type": "Bearer",
            "access_token": VALID_TOKEN,
        }))

    def _handle_create_product(self):
        body = self._read_json()
        product_id = next_product_id()

        product = self._normalize_product(body)
        product["productId"] = product_id
        PRODUCTS[product_id] = product

        self._send_json(make_response(data=product))

    def _handle_list_products(self, query):
        name = first_query_value(query, "name", "")
        category = first_query_value(query, "category", "")
        page_no = int(first_query_value(query, "pageNo", 1))
        page_size = int(first_query_value(query, "pageSize", 10))

        rows = list(PRODUCTS.values())
        if name:
            rows = [item for item in rows if name.lower() in item.get("name", "").lower()]
        if category:
            rows = [item for item in rows if category.lower() == item.get("category", "").lower()]

        total = len(rows)
        start = max(page_no - 1, 0) * page_size
        end = start + page_size

        self._send_json(make_response(data={
            "list": rows[start:end],
            "pageNo": page_no,
            "pageSize": page_size,
            "total": total,
        }))

    def _handle_detail_product(self, product_id):
        product = PRODUCTS.get(product_id)
        if not product:
            self._send_json(make_response(404, "product not found", None), status=404)
            return

        self._send_json(make_response(data=product))

    def _handle_update_product(self, product_id):
        if product_id not in PRODUCTS:
            self._send_json(make_response(404, "product not found", None), status=404)
            return

        body = self._read_json()
        updated = self._normalize_product({**PRODUCTS[product_id], **body})
        updated["productId"] = product_id
        PRODUCTS[product_id] = updated

        self._send_json(make_response(data=updated))

    def _handle_delete_product(self, product_id):
        if product_id not in PRODUCTS:
            self._send_json(make_response(404, "product not found", None), status=404)
            return

        deleted = PRODUCTS.pop(product_id)
        self._send_json(make_response(data={
            "productId": product_id,
            "deleted": True,
            "name": deleted.get("name"),
        }))

    def _normalize_product(self, body):
        return {
            "name": body.get("name", ""),
            "sku": body.get("sku", ""),
            "price": body.get("price", 0),
            "stock": body.get("stock", 0),
            "category": body.get("category", ""),
            "enabled": body.get("enabled", True),
            "tags": body.get("tags", []),
            "description": body.get("description", ""),
        }

    def _require_auth(self):
        auth_header = self.headers.get("authorization") or self.headers.get("Authorization")
        if auth_header != f"Bearer {VALID_TOKEN}":
            self._send_json(make_response(401, "unauthorized", None), status=401)
            return False
        return True

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}

        raw = self.rfile.read(length).decode("utf-8")
        if not raw:
            return {}

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            self._send_json(make_response(400, "invalid json body", None), status=400)
            return {}

    def _match_product_id(self, path):
        match = re.fullmatch(r"/api/demo/products/([^/]+)", path)
        if not match:
            return None
        return match.group(1)

    def _send_not_found(self):
        self._send_json(make_response(404, "not found", None), status=404)

    def _send_json(self, payload, status=200):
        response_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response_body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, x-tenant-id")
        self.end_headers()
        self.wfile.write(response_body)


def main():
    server = ThreadingHTTPServer((HOST, PORT), DemoRequestHandler)
    print(f"Demo backend is running at http://{HOST}:{PORT}")
    print("Index endpoint: GET /")
    print("Health endpoint: GET /api/demo/health")
    print("Token endpoint: POST /api/demo/auth/token")
    print("Product endpoint: /api/demo/products")
    server.serve_forever()


if __name__ == "__main__":
    main()
