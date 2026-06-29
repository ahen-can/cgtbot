"""

import json

from parser.html_parser import HTMLParser
from parser.pdf_parser import PDFParser


class Parser:

    def __init__(self):

        self.html = HTMLParser()

        self.pdf = PDFParser()

    def run(self):

        with open(
            "manifest.json",
            "r",
            encoding="utf-8"
        ) as f:

            manifest = json.load(f)

        html_count = 0
        pdf_count = 0

        for asset in manifest:

            if asset["asset_type"] == "html":

                self.html.parse(asset["local_path"])

                html_count += 1

            elif asset["asset_type"] == "pdf":

                self.pdf.parse(asset)

                pdf_count += 1

        print()
        print(f"HTML parsed : {html_count}")
        print(f"PDF parsed  : {pdf_count}")

        """



import json

from pathlib import Path

from parser.html_parser import HTMLParser
from parser.pdf_parser import PDFParser


class Parser:

    def __init__(self):

        self.html = HTMLParser()

        self.pdf = PDFParser()

    # ---------------------------------------------------------

    def run(self):

        with open(

            "manifest.json",

            "r",

            encoding="utf-8"

        ) as f:

            manifest = json.load(f)

        html_count = 0

        pdf_count = 0

        skipped = 0

        missing = 0

        for asset in manifest:

            path = Path(asset["local_path"])

            #
            # Skip files that failed download
            #

            if not path.exists():

                missing += 1

                print(f"Missing: {path}")

                continue

            #
            # HTML
            #

            if asset["asset_type"] == "html":

                self.html.parse(path)

                html_count += 1

                continue

            #
            # PDF
            #

            if asset["asset_type"] == "pdf":

                try:
                    self.pdf.parse(asset)
                    pdf_count += 1

                except Exception as e:

                    print()

                    print(f"FAILED PDF: {asset['local_path']}")

                    print(e)

                #self.pdf.parse(asset)

                pdf_count += 1

                continue

            #
            # Unsupported (for now)
            #

            skipped += 1

        print()

        print("=" * 50)

        print("Parsing Summary")

        print("=" * 50)

        print(f"HTML      : {html_count}")

        print(f"PDF       : {pdf_count}")

        print(f"Skipped   : {skipped}")

        print(f"Missing   : {missing}")