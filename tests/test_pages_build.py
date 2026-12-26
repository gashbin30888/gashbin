import tempfile
import unittest
from pathlib import Path

from scripts.build_pages import build_site


class GitHubPagesBuildTests(unittest.TestCase):
    def test_project_site_uses_repository_relative_assets_and_configured_api(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory)
            build_site(output, "https://flower-shop-api.onrender.com", "owner/flower-shop")

            html = (output / "index.html").read_text(encoding="utf-8")
            config = (output / "js" / "config.js").read_text(encoding="utf-8")
            css = (output / "css" / "main.css").read_text(encoding="utf-8")

            self.assertIn('href="css/main.css"', html)
            self.assertIn('src="js/config.js"', html)
            self.assertIn('src="img/logo%20hom.jpg"', html)
            self.assertIn('href="/flower-shop/"', html)
            self.assertIn('window.FLOWER_SHOP_API_URL = "https://flower-shop-api.onrender.com";', config)
            self.assertIn('window.FLOWER_SHOP_ASSET_BASE = "/flower-shop/";', config)
            self.assertIn('url("../img/kl.jpg")', css)

    def test_pages_build_rejects_non_https_backend_urls(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            with self.assertRaises(ValueError):
                build_site(Path(temporary_directory), "http://localhost:8000", "owner/flower-shop")


if __name__ == "__main__":
    unittest.main()
