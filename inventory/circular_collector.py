import requests

from bs4 import BeautifulSoup

from inventory.models import KnowledgeAsset
from inventory.utils import normalize_url


URL = "https://www.cgtmse.in/Circulars"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "X-Requested-With": "XMLHttpRequest"
}


class CircularCollector:

    def run(self):

        assets = []

        page = 1

        while True:

            print(f"Reading circular page {page}")

            payload = {
                "order": "Desc",
                "cols": "CircularNo",
                "CircularNo": "",
                "CircularTitle": "",
                "Year": "",
                "Section": "",
                "pageNo": page
            }

            response = requests.post(
                URL,
                headers=HEADERS,
                data=payload,
                timeout=30
            )

            response.raise_for_status()

            soup = BeautifulSoup(response.text, "lxml")

            found = 0

            seen = set()

            for a in soup.find_all("a", href=True):

                href = normalize_url(a["href"])

                if "Default/ViewFile" not in href:
                    continue

                if ".pdf" not in href.lower():
                    continue

                # Skip Hindi circulars
                
                title = a.get_text(" ", strip=True)
                
                href_lower = href.lower()
                title_lower = title.lower()

                if "hindi" in href_lower:
                    continue

                if "hindi" in title_lower:
                    continue


                

                if "Hindi" in title:
                    continue

                if href in seen:
                    continue


                seen.add(href)

                assets.append(

                    KnowledgeAsset(

                        title=title,

                        url=href,

                        hierarchy=["Circulars"],

                        asset_type="pdf",

                        downloaded=False

                    )

                )

                found += 1

            print(f"Found {found}")

            if found == 0:
                break

            page += 1

        return assets