"""import requests

from urllib.parse import urlparse

from bs4 import BeautifulSoup

from inventory.config import SITEMAP_URL, EXCLUDED_DOMAINS
from inventory.models import KnowledgeAsset


def get_sitemap_html():

    response = requests.get(
        SITEMAP_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    response.raise_for_status()

    return BeautifulSoup(response.text, "lxml")


def parse_tree():

    soup = get_sitemap_html()

    tree = soup.find("ol", class_="nested_with_switch")

    assets = []

    walk(tree, [], assets)

    return assets


def walk(node, path, assets):

    for li in node.find_all("li", recursive=False):

        a = li.find("a", recursive=False)

        if not a:
            continue

        en = a.find("en")

        if not en:
            continue

        title = en.get_text(strip=True)

        href = a.get("href", "").strip()

        current_path = path + [title]

        should_add = True

        # Skip placeholders
        if not href:
            should_add = False

        elif href == "#":
            should_add = False

        elif href.endswith("/#"):
            should_add = False

        elif href.startswith("javascript:"):
            should_add = False

        else:
            domain = urlparse(href).netloc

            if domain in EXCLUDED_DOMAINS:
                should_add = False

        if should_add:

            assets.append(
                KnowledgeAsset(
                    title=title,
                    url=href,
                    hierarchy=current_path,
                    asset_type="html"
                )
            )

        # IMPORTANT:
        # Always walk children,
        # even if parent wasn't added.

        child = li.find(["ol", "ul"], recursive=False)

        if child:
            walk(child, current_path, assets)




            """



import requests
from bs4 import BeautifulSoup

from inventory.config import SITEMAP_URL
from inventory.models import KnowledgeAsset


def get_sitemap_html():

    response = requests.get(
        SITEMAP_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    response.raise_for_status()

    return BeautifulSoup(response.text, "lxml")


def parse_tree():

    soup = get_sitemap_html()

    tree = soup.find("ol", class_="nested_with_switch")

    assets = []

    walk(tree, [], assets)

    return assets


def walk(node, path, assets):

    for li in node.find_all("li", recursive=False):

        a = li.find("a", recursive=False)

        if not a:
            continue

        en = a.find("en")

        if not en:
            continue

        title = en.get_text(strip=True)

        href = a.get("href", "").strip()

        current_path = path + [title]

        if (
            href
            and href != "#"
            and not href.endswith("/#")
            and not href.startswith("javascript:")
        ):

            href_lower = href.lower()

            if (
                "default/viewfile" in href_lower
                or ".pdf" in href_lower
            ):
                asset_type = "pdf"
            else:
                asset_type = "html"

            assets.append(

                KnowledgeAsset(

                    title=title,

                    url=href,

                    hierarchy=current_path,

                    asset_type=asset_type,

                    downloaded=False

                )

            )

        child = li.find(["ol", "ul"], recursive=False)

        if child:

            walk(child, current_path, assets)