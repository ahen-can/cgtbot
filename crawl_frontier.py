import json

from inventory.document_collector import DocumentCollector
from inventory.inventory_builder import InventoryBuilder
from inventory.models import KnowledgeAsset


# ==========================================================
# Load inventory
# ==========================================================

with open(
    "knowledge_inventory.json",
    "r",
    encoding="utf-8"
) as f:

    inventory = json.load(f)


# ==========================================================
# Convert inventory to quick lookup
# ==========================================================

known_urls = {

    asset["url"]

    for asset in inventory

}

collector = DocumentCollector()

new_html = []
new_documents = []

html_assets = [

    asset

    for asset in inventory

    if asset["asset_type"] == "html"

]

print("=" * 60)
print("CRAWL FRONTIER")
print("=" * 60)

print(f"\nChecking {len(html_assets)} HTML pages...\n")


# ==========================================================
# Crawl every known HTML page
# ==========================================================

for index, asset in enumerate(html_assets, start=1):

    print("-" * 60)
    print(f"[{index}/{len(html_assets)}]")
    print(asset["url"])

    #
    # ------------------------------------------------------
    # Discover HTML pages
    # ------------------------------------------------------
    #

    try:

        links = collector.discover_html_links(
            asset["url"]
        )

        for url in links:

            if url in known_urls:
                continue

            known_urls.add(url)

            html_asset = KnowledgeAsset(

                title="HTML",

                url=url,

                hierarchy=[],

                asset_type="html",

                downloaded=False

            )

            inventory.append(html_asset.to_dict())

            new_html.append(html_asset)

            print("NEW HTML:", url)

    except Exception as e:

        print("HTML discovery failed")

        print(e)

    #
    # ------------------------------------------------------
    # Discover documents
    # ------------------------------------------------------
    #

    try:

        docs = collector.collect_from_page(

            asset["url"],

            hierarchy=[]

        )

        for doc in docs:

            if doc.url in known_urls:
                continue

            known_urls.add(doc.url)

            inventory.append(doc.to_dict())

            new_documents.append(doc)

            print("NEW DOC :", doc.title)

    except Exception as e:

        print("Document discovery failed")

        print(e)


# ==========================================================
# Save inventory
# ==========================================================

builder = InventoryBuilder()

builder.assets = [

    KnowledgeAsset(**asset)

    if isinstance(asset, dict)

    else asset

    for asset in inventory

]

builder.save()

print()

print("=" * 60)
print("SUMMARY")
print("=" * 60)

print(f"New HTML pages : {len(new_html)}")

print(f"New documents  : {len(new_documents)}")