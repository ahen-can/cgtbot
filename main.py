"""
from inventory.sitemap_parser import get_sitemap_html

print("=" * 50)
print("CGTMSE Inventory Builder")
print("=" * 50)

print("\nDownloading sitemap...")

soup = get_sitemap_html()

print("Done.")

# -------- TEMP DEBUG CODE --------
tree = soup.find("ol", class_="nested_with_switch")

if tree:
    print(tree.prettify()[:6000])
else:
    print("Couldn't find the sitemap tree.")


"""
"""
from inventory.html_discovery import get_page
from inventory.html_discovery import find_pdf_links

url = "https://www.cgtmse.in/Home/VS/45"

print(f"Visiting {url}\n")

soup = get_page(url)

pdfs = find_pdf_links(soup)

print(f"Found {len(pdfs)} PDF links\n")

for pdf in pdfs:
    print(pdf)
"""

"""
from inventory.inventory_builder import InventoryBuilder
from inventory.sitemap_parser import parse_tree
from inventory.document_collector import DocumentCollector
from inventory.circular_collector import CircularCollector

from downloader.downloader import Downloader
from manifest.manifest_builder import ManifestBuilder
from parser.parser import Parser


if __name__ == "__main__":

    print("=" * 60)
    print("CGTMSE Inventory Builder")
    print("=" * 60)

    inventory = []

    # ----------------------------------------------------
    # Sitemap
    # ----------------------------------------------------

    print("\nCollecting sitemap...")

    sitemap_assets = parse_tree()

    print(f"Collected {len(sitemap_assets)} sitemap assets")

    inventory.extend(sitemap_assets)

    # ----------------------------------------------------
    # Discover documents from HTML pages
    # ----------------------------------------------------

    print("\nDiscovering documents from HTML pages...")

    collector = DocumentCollector()

    discovered = 0

    html_assets = [
        asset
        for asset in sitemap_assets
        if asset.asset_type == "html"
    ]

    total = len(html_assets)

    for index, asset in enumerate(html_assets, start=1):

        #
        # Circulars are handled separately.
        #

        if asset.url.rstrip("/").endswith("/Circulars"):
            print(f"\n[{index}/{total}] Skipping Circulars page")
            continue

        print(f"\n[{index}/{total}] {asset.title}")

        try:

            docs = collector.collect_from_page(

                asset.url,

                asset.hierarchy

            )

            inventory.extend(docs)

            discovered += len(docs)

            print("=" * 60)
            print(asset.url)
            print(f"Found {len(docs)} documents")

            for d in docs:

                print(f"   - {d.title}")

        except Exception as e:

            print("=" * 60)
            print(f"FAILED: {asset.url}")
            print(e)

    print()

    print(f"Discovered {discovered} documents")

    # ----------------------------------------------------
    # Circular Repository
    # ----------------------------------------------------

    print("\nCollecting circular repository...")

    circulars = CircularCollector().run()

    print(f"Collected {len(circulars)} circular documents")

    inventory.extend(circulars)

    # ----------------------------------------------------
    # Deduplicate
    # ----------------------------------------------------

    print("\nRemoving duplicates...")

    unique = {}

    for asset in inventory:

        unique[asset.url] = asset

    inventory = list(unique.values())

    print(f"{len(inventory)} unique assets")

    # ----------------------------------------------------
    # Save inventory
    # ----------------------------------------------------

    print("\nSaving inventory...")

    builder = InventoryBuilder()

    builder.assets = inventory

    builder.save()

    print("\nInventory build complete.")

    # ----------------------------------------------------
    # Downloader
    # ----------------------------------------------------

    Downloader().run()

    # ----------------------------------------------------
    # Manifest
    # ----------------------------------------------------

    # ManifestBuilder().run()

    # ----------------------------------------------------
    # Parser
    # ----------------------------------------------------

    # Parser().run()

    BEFORE CRAWL FRONTIER"""



"""from inventory.inventory_builder import InventoryBuilder
from inventory.sitemap_parser import parse_tree
from inventory.document_collector import DocumentCollector
from inventory.circular_collector import CircularCollector

from downloader.downloader import Downloader
from manifest.manifest_builder import ManifestBuilder
from parser.parser import Parser

from inventory.models import KnowledgeAsset


if __name__ == "__main__":

    print("=" * 60)
    print("CGTMSE Inventory Builder")
    print("=" * 60)

    inventory = []

    collector = DocumentCollector()

    # ====================================================
    # Sitemap
    # ====================================================

    print("\nCollecting sitemap...")

    sitemap_assets = parse_tree()

    print(f"Collected {len(sitemap_assets)} sitemap assets")

    inventory.extend(sitemap_assets)

    # ====================================================
    # Crawl Frontier
    # ====================================================

    print("\nStarting recursive crawl...")

    #
    # Every URL we've already seen
    #

    seen_urls = {

        asset.url

        for asset in inventory

    }

    #
    # Queue of HTML pages still to crawl
    #

    html_queue = [

        asset

        for asset in sitemap_assets

        if asset.asset_type == "html"

    ]

    crawled = set()

    discovered_documents = 0
    discovered_html = 0

    while html_queue:

        asset = html_queue.pop(0)

        #
        # Already crawled?
        #

        if asset.url in crawled:
            continue

        crawled.add(asset.url)

        #
        # Circulars handled separately
        #

        if asset.url.rstrip("/").endswith("/Circulars"):
            continue

        print("\n" + "=" * 60)
        print(asset.title)
        print(asset.url)

        # ------------------------------------------------
        # Discover documents
        # ------------------------------------------------

        try:

            docs = collector.collect_from_page(

                asset.url,

                asset.hierarchy

            )

            added = 0

            for doc in docs:

                if doc.url in seen_urls:
                    continue

                seen_urls.add(doc.url)

                inventory.append(doc)

                added += 1

            discovered_documents += added

            print(f"Documents discovered : {added}")

        except Exception as e:

            print("Document discovery failed")

            print(e)

        # ------------------------------------------------
        # Discover NEW HTML pages
        # ------------------------------------------------

        try:

            links = collector.discover_html_links(

                asset.url

            )

            new_pages = 0

            for url in links:

                if url in seen_urls:
                    continue

                seen_urls.add(url)

                html_asset = KnowledgeAsset(

                    title="HTML",

                    url=url,

                    hierarchy=asset.hierarchy,

                    asset_type="html",

                    downloaded=False

                )

                inventory.append(html_asset)

                html_queue.append(html_asset)

                new_pages += 1

            discovered_html += new_pages

            print(f"New HTML pages      : {new_pages}")

        except Exception as e:

            print("HTML discovery failed")

            print(e)

    # ====================================================
    # Circulars
    # ====================================================

    print("\nCollecting circular repository...")

    circulars = CircularCollector().run()

    print(f"Collected {len(circulars)} circular documents")

    inventory.extend(circulars)

    # ====================================================
    # Deduplicate
    # ====================================================

    print("\nRemoving duplicates...")

    unique = {}

    for asset in inventory:

        unique[asset.url] = asset

    inventory = list(unique.values())

    print(f"{len(inventory)} unique assets")

    # ====================================================
    # Save Inventory
    # ====================================================

    print("\nSaving inventory...")

    builder = InventoryBuilder()

    builder.assets = inventory

    builder.save()

    print("\nInventory build complete.")

    print("\nSummary")
    print("-" * 60)
    print(f"HTML pages crawled      : {len(crawled)}")
    print(f"New HTML pages found    : {discovered_html}")
    print(f"Documents discovered    : {discovered_documents}")
    print(f"Total inventory assets  : {len(inventory)}")

    # ====================================================
    # Downloader
    # ====================================================

    Downloader().run()

    # ====================================================
    # Manifest
    # ====================================================

    # ManifestBuilder().run()

    # ====================================================
    # Parser
    # ====================================================

    # Parser().run()



    Before knowledge assets queue thingy"""


from inventory.inventory_builder import InventoryBuilder
from inventory.sitemap_parser import parse_tree
from inventory.document_collector import DocumentCollector
from inventory.circular_collector import CircularCollector

from inventory.tender_collector import TenderCollector

from downloader.downloader import Downloader
from manifest.manifest_builder import ManifestBuilder
from parser.parser import Parser


if __name__ == "__main__":

    print("=" * 60)
    print("CGTMSE Inventory Builder")
    print("=" * 60)

    inventory = []

    collector = DocumentCollector()

    # ====================================================
    # Sitemap
    # ====================================================

    print("\nCollecting sitemap...")

    sitemap_assets = parse_tree()

    print(f"Collected {len(sitemap_assets)} sitemap assets")

    inventory.extend(sitemap_assets)

    # ====================================================
    # Crawl Frontier
    # ====================================================

    print("\nStarting recursive crawl...")

    #
    # Every asset already known
    #

    seen_urls = {
        asset.url
        for asset in inventory
    }

    #
    # Queue of HTML pages
    #

    html_queue = [
        asset
        for asset in sitemap_assets
        if asset.asset_type == "html"
    ]

    #
    # Prevent duplicate queue entries
    #

    queued_urls = {
        asset.url
        for asset in html_queue
    }

    #
    # Prevent crawling twice
    #

    crawled = set()

    discovered_documents = 0
    discovered_html = 0

    while html_queue:

        asset = html_queue.pop(0)

        #
        # Already crawled?
        #

        if asset.url in crawled:
            continue

        crawled.add(asset.url)

        #
        # Circular repository handled separately
        #

        if asset.url.rstrip("/").endswith("/Circulars"):
            continue

        print("\n" + "=" * 60)
        print(asset.title)
        print(asset.url)

        # ------------------------------------------------
        # Discover documents
        # ------------------------------------------------

        try:

            docs = collector.collect_from_page(

                asset.url,

                asset.hierarchy

            )

            added = 0

            for doc in docs:

                if doc.url in seen_urls:
                    continue

                seen_urls.add(doc.url)

                inventory.append(doc)

                added += 1

            discovered_documents += added

            print(f"Documents discovered : {added}")

        except Exception as e:

            print("Document discovery failed")
            print(e)

        # ------------------------------------------------
        # Discover NEW HTML pages
        # ------------------------------------------------

        try:

            html_assets = collector.discover_html_assets(

                asset.url,

                asset.hierarchy

            )

            added = 0

            for page in html_assets:

                #
                # Already known?
                #

                if page.url in seen_urls:
                    continue

                #
                # Already waiting in queue?
                #

                if page.url in queued_urls:
                    continue

                seen_urls.add(page.url)

                queued_urls.add(page.url)

                inventory.append(page)

                html_queue.append(page)

                added += 1

            discovered_html += added

            print(f"New HTML pages      : {added}")

        except Exception as e:

            print("HTML discovery failed")
            print(e)

    # ====================================================
    # Circular Repository
    # ====================================================

    print("\nCollecting circular repository...")

    circulars = CircularCollector().run()

    print(f"Collected {len(circulars)} circular documents")

    inventory.extend(circulars)

        # ====================================================
    # Tenders
    # ====================================================

    print("\nCollecting tenders...")

    tenders = TenderCollector().run()

    print(f"Collected {len(tenders)} tender pages")

    inventory.extend(tenders)

    # ====================================================
    # Deduplicate
    # ====================================================

    print("\nRemoving duplicates...")

    unique = {}

    for asset in inventory:
        unique[asset.url] = asset

    inventory = list(unique.values())

    print(f"{len(inventory)} unique assets")

    # ====================================================
    # Save Inventory
    # ====================================================

    print("\nSaving inventory...")

    builder = InventoryBuilder()

    builder.assets = inventory

    builder.save()

    print("\nInventory build complete.")

    print("\nSummary")
    print("-" * 60)
    print(f"HTML pages crawled      : {len(crawled)}")
    print(f"New HTML pages found    : {discovered_html}")
    print(f"Documents discovered    : {discovered_documents}")
    print(f"Total inventory assets  : {len(inventory)}")

    # ====================================================
    # Downloader
    # ====================================================

    #Downloader().run()

    # ====================================================
    # Manifest
    # ====================================================

    ManifestBuilder().run()

    # ====================================================
    # Parser
    # ====================================================

    Parser().run()


