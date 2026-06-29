import json
from pathlib import Path
from urllib.parse import urlparse, unquote

import requests


class Downloader:

    def __init__(self):

        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent": "Mozilla/5.0"
        })

        # -------------------------------------------------
        # HTML folder
        # -------------------------------------------------

        self.html_folder = Path("data/html")

        self.html_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        # -------------------------------------------------
        # Document folders
        # -------------------------------------------------

        self.document_root = Path("data/documents")

        self.document_root.mkdir(
            parents=True,
            exist_ok=True
        )

        self.document_folders = {

            "pdf": self.document_root / "pdf",

            "doc": self.document_root / "doc",

            "docx": self.document_root / "docx",

            "xls": self.document_root / "xls",

            "xlsx": self.document_root / "xlsx",

            "ppt": self.document_root / "ppt",

            "pptx": self.document_root / "pptx",

            "csv": self.document_root / "csv",

            "zip": self.document_root / "zip",

            "rar": self.document_root / "rar",

            #
            # Default fallback
            #

            "document": self.document_root / "unknown",

            "unknown": self.document_root / "unknown",

        }

        for folder in self.document_folders.values():

            folder.mkdir(
                parents=True,
                exist_ok=True
            )

    # ---------------------------------------------------------

    def filename_from_url(self, asset):

        url = asset["url"]

        parsed = urlparse(url)

        filename = unquote(parsed.path.split("/")[-1])

        #
        # CGTMSE stores filenames inside id=
        #

        if "id=" in parsed.query:

            filename = unquote(

                parsed.query
                .split("id=")[1]
                .split("&")[0]

            )

        #
        # fallback
        #

        if not filename:

            filename = asset["title"]

        #
        # Windows-safe filename
        #

        bad_chars = '\\/:*?"<>|'

        for c in bad_chars:

            filename = filename.replace(c, "_")

        #
        # HTML pages
        #

        if asset["asset_type"] == "html":

            if not filename.lower().endswith(".html"):

                filename += ".html"

        return filename

    # ---------------------------------------------------------

    def download_asset(self, asset):

        filename = self.filename_from_url(asset)

        #
        # Destination folder
        #

        if asset["asset_type"] == "html":

            destination = self.html_folder / filename

        else:

            folder = self.document_folders.get(

                asset["asset_type"],

                self.document_folders["unknown"]
                

            )

            destination = folder / filename
            print(destination)

        #
        # Resume support
        #

        if destination.exists():

            asset["downloaded"] = True

            print(f"SKIP  {filename}")

            return

        #
        # Download
        #

        response = self.session.get(

            asset["url"],

            timeout=120,

            stream=True

        )

        response.raise_for_status()

        #
        # Save
        #

        if asset["asset_type"] == "html":

            destination.write_text(

                response.text,

                encoding="utf-8"

            )

        else:

            with open(destination, "wb") as f:

                for chunk in response.iter_content(

                    chunk_size=8192

                ):

                    if chunk:

                        f.write(chunk)

        asset["downloaded"] = True

        print(f"OK    {filename}")

    # ---------------------------------------------------------

    def run(

        self,

        inventory_path="knowledge_inventory.json"

    ):

        with open(

            inventory_path,

            "r",

            encoding="utf-8"

        ) as f:

            inventory = json.load(f)

        total = len(inventory)

        print(f"\nDownloading {total} assets...\n")

        for i, asset in enumerate(

            inventory,

            start=1

        ):

            print(

                f"[{i}/{total}]",

                end=" "

            )

            try:

                self.download_asset(asset)

            except Exception as e:

                print(

                    f"FAILED: {asset['title']}"

                )

                print(e)

        #
        # Save updated inventory
        #

        with open(

            inventory_path,

            "w",

            encoding="utf-8"

        ) as f:

            json.dump(

                inventory,

                f,

                indent=4,

                ensure_ascii=False

            )

        print("\nDownload complete.")