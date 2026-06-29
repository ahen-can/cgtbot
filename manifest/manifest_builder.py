import json

from pathlib import Path
from urllib.parse import urlparse, unquote


class ManifestBuilder:

    def __init__(self):

        self.html_folder = Path("data/html")

        self.document_folder = Path("data/documents")

    # ---------------------------------------------------------

    def filename_from_asset(self, asset):

        parsed = urlparse(asset["url"])

        filename = unquote(parsed.path.split("/")[-1])

        #
        # CGTMSE stores filenames inside ?id=
        #

        if "id=" in parsed.query:

            filename = unquote(

                parsed.query
                .split("id=")[1]
                .split("&")[0]

            )

        if not filename:

            filename = asset["title"]

        #
        # Windows safe
        #

        bad = '\\/:*?"<>|'

        for c in bad:

            filename = filename.replace(c, "_")

        #
        # HTML
        #

        if asset["asset_type"] == "html":

            if not filename.lower().endswith(".html"):

                filename += ".html"

            return str(

                self.html_folder / filename

            )

        #
        # Documents
        #

        folder = self.document_folder / asset["asset_type"]

        return str(folder / filename)

    # ---------------------------------------------------------

    def run(self):

        with open(

            "knowledge_inventory.json",

            "r",

            encoding="utf-8"

        ) as f:

            inventory = json.load(f)

        manifest = []

        for asset in inventory:

            item = asset.copy()

            item["local_path"] = self.filename_from_asset(asset)

            manifest.append(item)

        with open(

            "manifest.json",

            "w",

            encoding="utf-8"

        ) as f:

            json.dump(

                manifest,

                f,

                indent=4,

                ensure_ascii=False

            )

        print(f"Manifest created ({len(manifest)} assets)")