import argparse
import json
import logging
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from backend.database import DATABASE_ERRORS, create_order, get_products, initialize_database


ROOT = Path(__file__).resolve().parent.parent
MAX_REQUEST_BYTES = 64 * 1024
PUBLIC_SUFFIXES = {".avif", ".css", ".html", ".jpeg", ".jpg", ".js", ".png", ".ttf", ".webp"}


class FlowerShopHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.add_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def allowed_origins(self):
        return {
            origin.strip().rstrip("/")
            for origin in os.environ.get("FLOWER_SHOP_ALLOWED_ORIGINS", "").split(",")
            if origin.strip()
        }

    def add_cors_headers(self):
        origin = self.headers.get("Origin")
        self.send_header("Vary", "Origin")
        if origin and origin.rstrip("/") in self.allowed_origins():
            self.send_header("Access-Control-Allow-Origin", origin)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            self.path = "/frontend/main.html"
            super().do_GET()
        elif path == "/api/health":
            self.send_json(200, {"status": "ok"})
        elif path == "/api/products":
            try:
                self.send_json(200, {"products": get_products()})
            except DATABASE_ERRORS:
                logging.exception("Unable to load flower shop products")
                self.send_json(500, {"error": "نەتوانرا بەرهەمەکان بار بکرێن."})
        elif path.startswith("/api/"):
            self.send_json(404, {"error": "ئەم داواکارییە نەدۆزرایەوە."})
        elif self.is_public_static_path(path):
            super().do_GET()
        else:
            self.send_error(404)

    def do_HEAD(self):
        path = urlsplit(self.path).path
        if path == "/":
            self.path = "/frontend/main.html"
            super().do_HEAD()
        elif self.is_public_static_path(path):
            super().do_HEAD()
        else:
            self.send_error(404)

    def do_POST(self):
        if urlsplit(self.path).path != "/api/orders":
            self.send_json(404, {"error": "ئەم داواکارییە نەدۆزرایەوە."})
            return

        content_length = self.headers.get("Content-Length", "")
        if not content_length.isdigit() or int(content_length) > MAX_REQUEST_BYTES:
            self.send_json(413, {"error": "قەبارەی داواکارییەکە زۆرە."})
            return

        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "داواکارییەکە دەبێت JSON بێت."})
            return

        try:
            payload = json.loads(self.rfile.read(int(content_length)))
            order = create_order(payload)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "زانیاری نادروستە."})
            return
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        except DATABASE_ERRORS:
            logging.exception("Unable to save flower shop order")
            self.send_json(500, {"error": "تۆمارکردنی داواکاری سەرکەوتوو نەبوو. تکایە دووبارە هەوڵ بدەرەوە."})
            return

        self.send_json(201, order)

    def do_OPTIONS(self):
        origin = self.headers.get("Origin", "").rstrip("/")
        method = self.headers.get("Access-Control-Request-Method", "")
        if (
            not urlsplit(self.path).path.startswith("/api/")
            or origin not in self.allowed_origins()
            or method not in {"GET", "POST"}
        ):
            self.send_error(403)
            return

        self.send_response(204)
        self.add_cors_headers()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Content-Length", "0")
        self.end_headers()

    @staticmethod
    def is_public_static_path(path):
        return path == "/" or Path(path).suffix.lower() in PUBLIC_SUFFIXES

    def log_message(self, format_string, *args):
        logging.info("%s - %s", self.address_string(), format_string % args)


def main():
    parser = argparse.ArgumentParser(description="Run the flower shop website and order API.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (use 0.0.0.0 for local Wi-Fi access).")
    parser.add_argument("--port", type=int, default=8000, help="Port to serve on.")
    args = parser.parse_args()

    initialize_database()
    server = ThreadingHTTPServer((args.host, args.port), FlowerShopHandler)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print("Flower shop running at http://{}:{}/".format(args.host, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
