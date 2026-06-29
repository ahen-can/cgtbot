import json
import requests

from bs4 import BeautifulSoup

from inventory.utils import normalize_url, is_document


HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def get_soup(url):

    response = requests.get(
        normalize_url(url),
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()

    return BeautifulSoup(
        response.text,
        "lxml"
    )


# ----------------------------------------------------------

with open(
    "knowledge_inventory.json",
    "r",
    encoding="utf-8"
) as f:

    inventory = json.load(f)

# ----------------------------------------------------------
# HTML pages already known
# ----------------------------------------------------------

known_html = {}

for asset in inventory:

    if asset["asset_type"] == "html":

        known_html[normalize_url(asset["url"])] = asset

print(f"Known HTML pages : {len(known_html)}")

# ----------------------------------------------------------
# Crawl every HTML page once
# ----------------------------------------------------------

new_pages = {}

visited = 0

for url in sorted(known_html):

    visited += 1

    print(
        f"[{visited}/{len(known_html)}] {url}"
    )

    try:

        soup = get_soup(url)

    except Exception as e:

        print("FAILED:", e)

        continue

    for a in soup.find_all("a", href=True):

        href = a.get("href")

        if not href:
            continue

        href = normalize_url(href)

        href_lower = href.lower()

        #
        # Ignore documents
        #

        if is_document(href):
            continue

        #
        # Ignore javascript/mail/tel
        #

        if (
            href_lower.startswith("javascript:")
            or href_lower.startswith("mailto:")
            or href_lower.startswith("tel:")
        ):
            continue

        #
        # Ignore anchors
        #

        #if "#" in href:
         #   continue

        from urllib.parse import urldefrag

        href, _ = urldefrag(href)

        #
        # Stay inside CGTMSE
        #

        if not href_lower.startswith("https://www.cgtmse.in"):
            continue

        #
        # Already known?
        #

        if href in known_html:
            continue

        #
        # New page
        #

        if href not in new_pages:

            title = a.get_text(" ", strip=True)

            new_pages[href] = title

# ----------------------------------------------------------

print()

print("=" * 60)

print("NEW HTML PAGES FOUND")

print("=" * 60)

if not new_pages:

    print("None")

else:

    for i, (url, title) in enumerate(

        sorted(new_pages.items()),

        start=1

    ):

        print(f"{i:3d}. {title}")

        print(f"     {url}")

print()

print(f"Total new HTML pages: {len(new_pages)}")