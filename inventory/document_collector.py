"""
import requests

from bs4 import BeautifulSoup

from inventory.models import KnowledgeAsset
from inventory.utils import (
    normalize_url,
    is_document,
    is_image,
)


class DocumentCollector:

    def __init__(self):

        self.headers = {
            "User-Agent": "Mozilla/5.0"
        }

    def collect_from_page(
        self,
        page_url: str,
        hierarchy: list[str]
    ):

        response = requests.get(
            page_url,
            headers=self.headers,
            timeout=30
        )

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        assets = []

        seen = set()

        for a in soup.find_all("a", href=True):

            href = normalize_url(a["href"])

            if href in seen:
                continue

            seen.add(href)

            if not is_document(href):
                continue

            if is_image(href):
                continue

            title = a.get_text(strip=True)

            if not title:
                title = href.split("/")[-1]

            assets.append(

                KnowledgeAsset(

                    title=title,

                    url=href,

                    hierarchy=hierarchy,

                    asset_type="pdf",

                    downloaded=False
                )

            )

        return assets
    
    """




"""
import requests

from bs4 import BeautifulSoup

from inventory.models import KnowledgeAsset
from inventory.utils import (
    normalize_url,
    is_document,
)


class DocumentCollector:

    def __init__(self):

        self.headers = {
            "User-Agent": "Mozilla/5.0"
        }

    def collect_from_page(
        self,
        page_url: str,
        hierarchy: list[str]
    ):

        response = requests.get(
            page_url,
            headers=self.headers,
            timeout=30
        )

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        assets = []

        seen = set()

        for a in soup.find_all("a", href=True):

            href = normalize_url(a["href"])

            if href in seen:
                continue

            seen.add(href)

            if not is_document(href):
                continue

            # Extract only English title if available
            en = a.find("en")

            if en:
                title = en.get_text(strip=True)
            else:
                title = a.get_text(" ", strip=True)

            if not title:
                title = href.split("/")[-1]

            assets.append(

                KnowledgeAsset(

                    title=title,

                    url=href,

                    hierarchy=hierarchy,

                    asset_type="pdf",

                    downloaded=False

                )

            )

        return assets
    
    BEFORE PLAYWRIGHT"""
import requests

from bs4 import BeautifulSoup

from inventory.models import KnowledgeAsset

from inventory.utils import (
    normalize_url,
    is_document,
    get_document_type,
    is_hindi,
)


class DocumentCollector:

    def __init__(self):

        self.headers = {
            "User-Agent": "Mozilla/5.0"
        }

    # --------------------------------------------------

    def get_soup(self, url):

        response = requests.get(
            normalize_url(url),
            headers=self.headers,
            timeout=30
        )

        response.raise_for_status()

        return BeautifulSoup(
            response.text,
            "lxml"
        )

    # --------------------------------------------------

    def collect_from_page(
        self,
        page_url,
        hierarchy
    ):

        soup = self.get_soup(page_url)

        # --------------------------------------------------
        # Remove hidden mobile navigation
        # --------------------------------------------------

        mobile_menu = soup.find("nav", id="cssmenu")

        if mobile_menu:
            mobile_menu.decompose()

        # --------------------------------------------------
        # Remove left sidebar
        # --------------------------------------------------

        leftbar = soup.find("div", class_="leftBar")

        if leftbar:
            leftbar.decompose()

        # --------------------------------------------------
        # Restrict search to actual page content
        # --------------------------------------------------

        content = soup.find("div", class_="bgChangescolor")

        if content:
            print("Using bgChangescolor")
        else:
            print("No bgChangescolor found, using whole page")        

        if content is None:
            content = soup

        # --------------------------------------------------

        assets = []

        seen = set()

        for a in content.find_all("a", href=True):

            href = normalize_url(a["href"])

            if href in seen:
                continue

            seen.add(href)

            if not is_document(href):
                continue

            en = a.find("en")

            if en:
                title = en.get_text(strip=True)
            else:
                title = a.get_text(" ", strip=True)

            if not title:
                title = href.split("/")[-1]

            if is_hindi(href, title):
                continue

            assets.append(

                KnowledgeAsset(

                    title=title,

                    url=href,

                    hierarchy=hierarchy,

                    asset_type=get_document_type(href),

                    downloaded=False

                )

            )

        return assets
    
    def discover_html_links(self, page_url):

        soup = self.get_soup(page_url)

        html_links = []

        seen = set()

        #
        # Things we never want to crawl
        #

        SKIP_EXTENSIONS = (

            ".jpg",
            ".jpeg",
            ".png",
            ".gif",
            ".bmp",
            ".svg",
            ".webp",
            ".pdf",
            ".doc",
            ".docx",
            ".xls",
            ".xlsx",
            ".ppt",
            ".pptx",
            ".csv",
            ".zip",
            ".rar",
            ".exe",

        )

        SKIP_KEYWORDS = (

            "/documentrepository/",
            "/ckfinder/",
            "/files/",
            "/galleryphotos/galleryalbum/",
            "/default/viewfile/",
            "path=photo",

        )

        for a in soup.find_all("a", href=True):

            href = normalize_url(a["href"]).strip()

            href_lower = href.lower()

            # ----------------------------------------
            # Duplicate
            # ----------------------------------------

            if href in seen:
                continue

            seen.add(href)

            # ----------------------------------------
            # Ignore javascript/mail/tel
            # ----------------------------------------

            if (
                href_lower.startswith("javascript:")
                or href_lower.startswith("mailto:")
                or href_lower.startswith("tel:")
                or href.endswith("#")
            ):
                continue

            # ----------------------------------------
            # Stay inside CGTMSE
            # ----------------------------------------

            if not href_lower.startswith("https://www.cgtmse.in"):
                continue

            # ----------------------------------------
            # Ignore downloadable documents
            # ----------------------------------------

            if is_document(href):
                continue

            # ----------------------------------------
            # Ignore images/assets
            # ----------------------------------------

            if any(href_lower.endswith(ext) for ext in SKIP_EXTENSIONS):
                continue

            if any(keyword in href_lower for keyword in SKIP_KEYWORDS):
                continue

            # ----------------------------------------
            # Ignore home page duplicates
            # ----------------------------------------

            if href_lower in (

                "https://www.cgtmse.in",
                "https://www.cgtmse.in/",

            ):
                continue

            # ----------------------------------------
            # Ignore login pages
            # ----------------------------------------

            if "login" in href_lower:
                continue

            html_links.append(href)

            print(f"Found {len(html_links)} HTML links")

        return html_links
    def discover_html_assets(
    self,
    page_url,
    hierarchy
):

        soup = self.get_soup(page_url)

        assets = []

        seen = set()

        for a in soup.find_all("a", href=True):

            href = normalize_url(a["href"])

            lower = href.lower()

            #
            # Skip image endpoints
            #

            if (
                ".jpg" in lower
                or ".jpeg" in lower
                or ".png" in lower
                or ".gif" in lower
                or ".svg" in lower
                or "path=photo" in lower
                or "path=subgalleryphoto" in lower
            ):
                continue

            if href in seen:
                continue

            seen.add(href)

            if is_document(href):
                continue

            if not href.startswith("https://www.cgtmse.in"):
                continue

            title = a.get_text(" ", strip=True)

            if not title:
                title = "HTML"

            assets.append(

                KnowledgeAsset(

                    title=title,

                    url=href,

                    hierarchy=hierarchy,

                    asset_type="html"

                )

            )

        return assets
