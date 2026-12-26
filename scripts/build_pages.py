import argparse
import json
import os
import shutil
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent.parent


def build_site(output_directory, api_base_url, repository):
    api_url = urlsplit(api_base_url)
    if api_url.scheme != "https" or not api_url.netloc or api_url.path not in ("", "/"):
        raise ValueError("FLOWER_SHOP_API_URL must be an HTTPS origin, for example https://flower-shop-api.onrender.com")
    if "/" not in repository:
        raise ValueError("GITHUB_REPOSITORY must have the owner/repository format.")

    repository_name = repository.split("/", 1)[1]
    base_path = "/" if repository_name.endswith(".github.io") else f"/{repository_name}/"
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    (output_directory / "css").mkdir(exist_ok=True)
    (output_directory / "js").mkdir(exist_ok=True)

    main_html = (ROOT / "frontend" / "main.html").read_text(encoding="utf-8")
    main_html = main_html.replace('/frontend/css/main.css', 'css/main.css')
    main_html = main_html.replace('/frontend/js/config.js', 'js/config.js')
    main_html = main_html.replace('/frontend/js/main.js', 'js/main.js')
    main_html = main_html.replace('src="/img/', 'src="img/')
    main_html = main_html.replace('href="/"', f'href="{base_path}"')
    main_html = main_html.replace('href="/home.html"', 'href="home.html"')
    (output_directory / "index.html").write_text(main_html, encoding="utf-8")

    main_css = (ROOT / "frontend" / "css" / "main.css").read_text(encoding="utf-8")
    main_css = main_css.replace('url("/img/', 'url("../img/')
    main_css = main_css.replace('url("/font/', 'url("../font/')
    (output_directory / "css" / "main.css").write_text(main_css, encoding="utf-8")

    shutil.copy2(ROOT / "frontend" / "js" / "main.js", output_directory / "js" / "main.js")
    config = "window.FLOWER_SHOP_API_URL = {};\nwindow.FLOWER_SHOP_ASSET_BASE = {};\n".format(
        json.dumps(api_base_url.rstrip("/")),
        json.dumps(base_path),
    )
    (output_directory / "js" / "config.js").write_text(config, encoding="utf-8")

    for page in ROOT.glob("*.html"):
        shutil.copy2(page, output_directory / page.name)
    for stylesheet in ROOT.glob("*.css"):
        shutil.copy2(stylesheet, output_directory / stylesheet.name)
    shutil.copytree(ROOT / "img", output_directory / "img", dirs_exist_ok=True)
    shutil.copytree(ROOT / "font", output_directory / "font", dirs_exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Build the static site for GitHub Pages.")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "pages")
    args = parser.parse_args()

    api_url = os.environ.get("FLOWER_SHOP_API_URL", "").strip()
    repository = os.environ.get("GITHUB_REPOSITORY", "").strip()
    if not api_url:
        parser.error("Set FLOWER_SHOP_API_URL to the deployed backend HTTPS origin.")
    if not repository:
        parser.error("Set GITHUB_REPOSITORY to owner/repository.")
    try:
        build_site(args.output, api_url, repository)
    except ValueError as error:
        parser.error(str(error))
    print("GitHub Pages site built at {}".format(args.output))


if __name__ == "__main__":
    main()
