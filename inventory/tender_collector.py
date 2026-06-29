import requests

from bs4 import BeautifulSoup

from inventory.models import KnowledgeAsset
from inventory.utils import normalize_url


URL = "https://www.cgtmse.in/Tenders"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "X-Requested-With": "XMLHttpRequest"
}


class TenderCollector:

    def run(self):

        assets = []

        page = 1

        seen = set()

        while True:

            print(f"Reading tender page {page}")

            response = requests.post(

                URL,

                headers=HEADERS,

                data={

                    "pageNo": page

                },

                timeout=30

            )

            response.raise_for_status()

            soup = BeautifulSoup(

                response.text,

                "lxml"

            )

            #
            # Tender details links look like:
            #
            # /Tenders/TenderDetails/58
            #

            found = 0

            for a in soup.find_all("a", href=True):

                href = normalize_url(

                    a["href"]

                )

                if "/Tenders/TenderDetails/" not in href:

                    continue

                if href in seen:

                    continue

                seen.add(href)

                title = a.get_text(

                    " ",

                    strip=True

                )

                assets.append(

                    KnowledgeAsset(

                        title=title,

                        url=href,

                        hierarchy=[

                            "Tenders"

                        ],

                        asset_type="html",

                        downloaded=False

                    )

                )

                found += 1

            print(f"Found {found}")

            if found == 0:

                break

            page += 1

        return assets