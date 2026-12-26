import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import database


class FlowerShopDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "test.db"
        database.initialize_database(self.database_path)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_catalog_is_seeded_once_and_contains_both_categories(self):
        first_load = database.get_products(self.database_path)
        database.initialize_database(self.database_path)
        second_load = database.get_products(self.database_path)

        self.assertEqual(len(first_load), len(database.PRODUCTS))
        self.assertEqual(len(second_load), len(first_load))
        self.assertEqual({product["category"] for product in first_load}, {"natural", "artificial"})

    def test_order_saves_server_calculated_total_and_item_snapshot(self):
        order = database.create_order(
            {
                "name": "کڕیار",
                "phone": "07709712540",
                "address": "کەلار، ناونیشانی تاقیکردنەوە",
                "items": [
                    {"product_id": "natural-01", "quantity": 2},
                    {"product_id": "artificial-01", "quantity": 1},
                ],
            },
            self.database_path,
        )

        self.assertEqual(order["reference"], "FS-000001")
        self.assertEqual(order["total_iqd"], 83000)
        with database.connect_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) AS count FROM order_items").fetchone()["count"], 2)
            self.assertEqual(connection.execute("SELECT total_iqd FROM orders").fetchone()["total_iqd"], 83000)

    def test_order_rejects_unknown_products_and_invalid_quantities(self):
        base_order = {
            "name": "کڕیار",
            "phone": "07709712540",
            "address": "کەلار، ناونیشانی تاقیکردنەوە",
        }
        for item in (
            {"product_id": "unknown-product", "quantity": 1},
            {"product_id": "natural-01", "quantity": 21},
            {"product_id": "natural-01", "quantity": True},
        ):
            with self.subTest(item=item), self.assertRaises(ValueError):
                database.create_order({**base_order, "items": [item]}, self.database_path)

        with database.connect_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) AS count FROM orders").fetchone()["count"], 0)

    @patch("backend.database.psycopg.connect")
    def test_database_url_selects_postgresql_and_adapts_placeholders(self, connect):
        with patch.dict("os.environ", {"DATABASE_URL": "postgresql://example.invalid/shop"}):
            with database.connect_database() as connection:
                self.assertTrue(connection.is_postgres)
                connection.execute("SELECT ? AS value", (7,))

        connect.assert_called_once_with(
            "postgresql://example.invalid/shop",
            row_factory=database.dict_row,
        )
        connect.return_value.execute.assert_called_once_with("SELECT %s AS value", (7,))


if __name__ == "__main__":
    unittest.main()
