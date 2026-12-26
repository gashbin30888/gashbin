import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg.rows import dict_row


ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = ROOT / "data" / "flower_shop.db"
DATABASE_ERRORS = (sqlite3.Error, psycopg.Error)
PRODUCTS = [
    ("natural-01", "گوڵی جوان", "natural", 35000, "/img/nn11.jpg"),
    ("natural-02", "دەستەگوڵی نەرگس", "natural", 19000, "/img/mmm.jpg"),
    ("natural-03", "گوڵی ڕەنگاوڕەنگ", "natural", 25000, "/img/nn8.jpg"),
    ("natural-04", "دەستەگوڵی گوڵی سوور", "natural", 30000, "/img/nn10.jpg"),
    ("natural-05", "گوڵی گەشی بەهاری", "natural", 35000, "/img/m3.jpg"),
    ("natural-06", "دەستەگوڵی زەرد", "natural", 27000, "/img/m2.jpg"),
    ("natural-07", "گوڵی ناسک", "natural", 20000, "/img/m1.jpg"),
    ("natural-08", "دەستەگوڵی تایبەت", "natural", 45000, "/img/mf.jpg"),
    ("natural-09", "گوڵی مۆر", "natural", 50000, "/img/mg.jpg"),
    ("natural-10", "دەستەگوڵی کلاسیکی", "natural", 27000, "/img/kk.jpg"),
    ("natural-11", "گوڵی خۆشەویستی", "natural", 35000, "/img/hhh.jpg"),
    ("natural-12", "دەستەگوڵی جوان", "natural", 50000, "/img/jj.jpg"),
    ("natural-13", "گوڵی سوور و سپی", "natural", 45000, "/img/ll.jpg"),
    ("natural-14", "گوڵی باخچە", "natural", 20000, "/img/tt.jpg"),
    ("natural-15", "دەستەگوڵی شین", "natural", 40000, "/img/dd.jpg"),
    ("natural-16", "گوڵی نەرم", "natural", 35000, "/img/nn9.jpg"),
    ("artificial-01", "گوڵی دەستکردی بچووک", "artificial", 13000, "/img/v2.jpg"),
    ("artificial-02", "دەستەگوڵی دەستکرد", "artificial", 17000, "/img/v1.jpg"),
    ("artificial-03", "گوڵی دەستکردی زەرد", "artificial", 20000, "/img/flower_yellow2.jpg"),
    ("artificial-04", "گوڵی دەستکردی جوان", "artificial", 45000, "/img/nn6.jpg"),
    ("artificial-05", "دەستەگوڵی مۆدێرن", "artificial", 30000, "/img/f8.webp"),
    ("artificial-06", "گوڵی دەستکردی سوور", "artificial", 20000, "/img/f9.jpg"),
    ("artificial-07", "گوڵی دەستکردی ڕەنگین", "artificial", 25000, "/img/f3.jpg"),
    ("artificial-08", "دەستەگوڵی تایبەتی", "artificial", 45000, "/img/f4.jpg"),
    ("artificial-09", "گوڵی دەستکردی جوان", "artificial", 40000, "/img/f5.jpg"),
    ("artificial-10", "گوڵی دەستکردی زەرد", "artificial", 27000, "/img/flower_yellow.avif"),
    ("artificial-11", "دەستەگوڵی باڵا", "artificial", 35000, "/img/f10.jpg"),
    ("artificial-12", "گوڵی دەستکردی تازە", "artificial", 30000, "/img/f11.jpg"),
    ("artificial-13", "دەستەگوڵی جوان", "artificial", 45000, "/img/nn21.jpg"),
]


class DatabaseConnection:
    def __init__(self, connection, is_postgres):
        self.connection = connection
        self.is_postgres = is_postgres

    def execute(self, query, parameters=()):
        if self.is_postgres:
            query = query.replace("?", "%s")
        return self.connection.execute(query, parameters)

    def executemany(self, query, parameters):
        if self.is_postgres:
            query = query.replace("?", "%s")
        return self.connection.executemany(query, parameters)

    def executescript(self, script):
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def __enter__(self):
        self.connection.__enter__()
        return self

    def __exit__(self, exception_type, exception, traceback):
        return self.connection.__exit__(exception_type, exception, traceback)

    def close(self):
        self.connection.close()


@contextmanager
def connect_database(database_path=None):
    database_url = os.environ.get("DATABASE_URL", "").strip() if database_path is None else ""
    if database_url:
        connection = DatabaseConnection(psycopg.connect(database_url, row_factory=dict_row), True)
    else:
        database_path = Path(database_path or DATABASE_PATH)
        database_path.parent.mkdir(parents=True, exist_ok=True)
        sqlite_connection = sqlite3.connect(database_path)
        sqlite_connection.row_factory = sqlite3.Row
        sqlite_connection.execute("PRAGMA foreign_keys = ON")
        connection = DatabaseConnection(sqlite_connection, False)

    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database(database_path=None):
    with connect_database(database_path) as connection:
        order_id_type = "BIGSERIAL PRIMARY KEY" if connection.is_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
        order_item_id_type = order_id_type
        order_reference_type = "BIGINT" if connection.is_postgres else "INTEGER"
        connection.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL CHECK (category IN ('natural', 'artificial')),
                price_iqd INTEGER NOT NULL CHECK (price_iqd > 0),
                image TEXT NOT NULL,
                available INTEGER NOT NULL DEFAULT 1 CHECK (available IN (0, 1))
            );
            CREATE TABLE IF NOT EXISTS orders (
                id {order_id_type},
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                total_iqd INTEGER NOT NULL CHECK (total_iqd > 0),
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS order_items (
                id {order_item_id_type},
                order_id {order_reference_type} NOT NULL REFERENCES orders(id),
                product_id TEXT NOT NULL REFERENCES products(id),
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 20),
                unit_price_iqd INTEGER NOT NULL CHECK (unit_price_iqd > 0)
            );
            """
        )
        count = connection.execute("SELECT COUNT(*) AS count FROM products").fetchone()["count"]
        if count == 0:
            connection.executemany(
                """
                INSERT INTO products (id, name, category, price_iqd, image)
                VALUES (?, ?, ?, ?, ?)
                """,
                PRODUCTS,
            )


def get_products(database_path=None):
    with connect_database(database_path) as connection:
        return [
            dict(product)
            for product in connection.execute(
                """
                SELECT id, name, category, price_iqd, image
                FROM products
                WHERE available = 1
                ORDER BY category, id
                """
            )
        ]


def create_order(payload, database_path=None):
    if not isinstance(payload, dict):
        raise ValueError("تکایە زانیاری داواکارییەکە بنێرە.")

    name = payload.get("name")
    phone = payload.get("phone")
    address = payload.get("address")
    items = payload.get("items")
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 100:
        raise ValueError("ناوی تەواو بنووسە.")
    if not isinstance(phone, str) or not re.fullmatch(r"[0-9+()\-\s]{7,20}", phone.strip()):
        raise ValueError("ژمارەی مۆبایلی دروست بنووسە.")
    if not isinstance(address, str) or not 5 <= len(address.strip()) <= 300:
        raise ValueError("ناونیشانی گەیاندن بنووسە.")
    if not isinstance(items, list) or not 1 <= len(items) <= 50:
        raise ValueError("سەبەتەکە بەتاڵە یان ژمارەی کاڵاکان دروست نییە.")

    quantities = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("کاڵای نادروست لە سەبەتەکەدا هەیە.")
        product_id = item.get("product_id")
        quantity = item.get("quantity")
        if (
            not isinstance(product_id, str)
            or not product_id
            or isinstance(quantity, bool)
            or not isinstance(quantity, int)
            or not 1 <= quantity <= 20
        ):
            raise ValueError("ژمارەی کاڵاکان دروست نییە.")
        quantities[product_id] = quantities.get(product_id, 0) + quantity
        if quantities[product_id] > 20:
            raise ValueError("بۆ هەر کاڵایەک زۆرترین ژمارە ٢٠ دانەیە.")

    with connect_database(database_path) as connection:
        product_ids = list(quantities)
        placeholders = ",".join("?" for _ in product_ids)
        products = connection.execute(
            f"""
            SELECT id, name, price_iqd
            FROM products
            WHERE available = 1 AND id IN ({placeholders})
            """,
            product_ids,
        ).fetchall()
        if len(products) != len(product_ids):
            raise ValueError("هەندێک کاڵا بەردەست نییە. سەبەتەکە نوێ بکەرەوە.")

        total = sum(product["price_iqd"] * quantities[product["id"]] for product in products)
        insert_order = """
            INSERT INTO orders (customer_name, phone, address, total_iqd, created_at)
            VALUES (?, ?, ?, ?, ?)
            """
        if connection.is_postgres:
            insert_order += " RETURNING id"
        cursor = connection.execute(
            insert_order,
            (
                name.strip(),
                phone.strip(),
                address.strip(),
                total,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )
        if connection.is_postgres:
            order_id = cursor.fetchone()["id"]
        else:
            order_id = connection.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        connection.executemany(
            """
            INSERT INTO order_items
                (order_id, product_id, product_name, quantity, unit_price_iqd)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (order_id, product["id"], product["name"], quantities[product["id"]], product["price_iqd"])
                for product in products
            ],
        )

    return {"order_id": order_id, "reference": "FS-{0:06d}".format(order_id), "total_iqd": total}
