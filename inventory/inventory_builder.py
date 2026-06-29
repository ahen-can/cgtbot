import json

from inventory.sitemap_parser import parse_tree
from inventory.document_collector import DocumentCollector


class InventoryBuilder:

    def __init__(self):

        self.assets = []

        self.document_collector = DocumentCollector()

    # ---------------------------------------------------

    def collect_sitemap(self):

        print("Collecting sitemap...")

        html_assets = parse_tree()

        self.assets.extend(html_assets)

        print(f"Collected {len(html_assets)} HTML assets")

    # ---------------------------------------------------

    def collect_homepage_documents(self):

        print("Collecting homepage documents...")

        docs = self.document_collector.collect_from_page(

            "https://www.cgtmse.in/Home",

            ["Homepage"]

        )

        self.assets.extend(docs)

        print(f"Collected {len(docs)} homepage documents")

    # ---------------------------------------------------

    def merge(self):

        print("Removing duplicates...")

        unique = {}

        for asset in self.assets:

            unique[asset.url] = asset

        self.assets = list(unique.values())

        print(f"{len(self.assets)} unique assets")

    # ---------------------------------------------------

    def save(self, filename="knowledge_inventory.json"):

        print("Saving inventory...")

        data = []

        for asset in self.assets:

            data.append({

                "title": asset.title,

                "url": asset.url,

                "hierarchy": asset.hierarchy,

                "asset_type": asset.asset_type,

                "downloaded": asset.downloaded

            })

        with open(

            filename,

            "w",

            encoding="utf-8"

        ) as f:

            json.dump(

                data,

                f,

                indent=4,

                ensure_ascii=False

            )

        print(f"Saved {len(data)} assets")

    # ---------------------------------------------------

    def run(self):

        print("=" * 60)

        print("CGTMSE Inventory Builder")

        print("=" * 60)

        print()

        self.collect_sitemap()

        print()

        self.collect_homepage_documents()

        print()

        self.merge()

        print()

        self.save()

        print()

        print("Inventory build complete.")