import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from backend import app, database


class ApiCorsTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temporary_directory.name) / "shop.db"
        database.initialize_database(database_path)
        self.products_patch = patch.object(app, "get_products", lambda: database.get_products(database_path))
        self.order_patch = patch.object(
            app,
            "create_order",
            lambda payload: database.create_order(payload, database_path),
        )
        self.environment_patch = patch.dict(
            os.environ,
            {"FLOWER_SHOP_ALLOWED_ORIGINS": "https://owner.github.io"},
        )
        self.products_patch.start()
        self.order_patch.start()
        self.environment_patch.start()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), app.FlowerShopHandler)
        self.server_thread = threading.Thread(target=self.server.serve_forever)
        self.server_thread.start()
        self.base_url = "http://127.0.0.1:{}".format(self.server.server_port)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.server_thread.join()
        self.environment_patch.stop()
        self.order_patch.stop()
        self.products_patch.stop()
        self.temporary_directory.cleanup()

    def request(self, path, origin, method="GET"):
        request = Request(self.base_url + path, method=method)
        request.add_header("Origin", origin)
        if method == "OPTIONS":
            request.add_header("Access-Control-Request-Method", "POST")
            request.add_header("Access-Control-Request-Headers", "content-type")
        try:
            with urlopen(request) as response:
                return response.status, response.headers
        except HTTPError as error:
            status, headers = error.code, error.headers
            error.close()
            return status, headers

    def test_configured_origin_can_fetch_api_and_preflight_orders(self):
        status, headers = self.request("/api/products", "https://owner.github.io")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "https://owner.github.io")

        status, headers = self.request("/api/orders", "https://owner.github.io", "OPTIONS")
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Methods"), "GET, POST, OPTIONS")

    def test_other_origins_do_not_receive_cors_permission(self):
        status, headers = self.request("/api/products", "https://other.github.io")
        self.assertEqual(status, 200)
        self.assertIsNone(headers.get("Access-Control-Allow-Origin"))

        status, _ = self.request("/api/orders", "https://other.github.io", "OPTIONS")
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
