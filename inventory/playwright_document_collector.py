from time import sleep

from bs4 import BeautifulSoup

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeout
)

from inventory.models import KnowledgeAsset

from inventory.utils import (
    normalize_url,
    is_document,
    is_image,
    is_hindi,
    get_document_type,
)


# ==========================================================
# Browser Manager
# ==========================================================

class BrowserManager:

    def __init__(self):

        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    # ------------------------------------------------------

    def start(self):

        self.playwright = sync_playwright().start()

        self.browser = self.playwright.chromium.launch(

            headless=True

        )

        self.context = self.browser.new_context(

            viewport={
                "width": 1600,
                "height": 1200
            },

            ignore_https_errors=True,

            java_script_enabled=True,

            user_agent=(
                "Mozilla/5.0 "
                "(Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 "
                "(KHTML, like Gecko) "
                "Chrome/138.0 Safari/537.36"
            )

        )

        self.page = self.context.new_page()

    # ------------------------------------------------------

    def stop(self):

        try:

            self.context.close()

        except:
            pass

        try:

            self.browser.close()

        except:
            pass

        try:

            self.playwright.stop()

        except:
            pass


# ==========================================================
# Page Renderer
# ==========================================================

class PageRenderer:

    def __init__(self, browser: BrowserManager):

        self.browser = browser

    # ------------------------------------------------------

    def render(self, url):

        page = self.browser.page

        try:

            page.goto(

                url,

                wait_until="domcontentloaded",

                timeout=60000

            )

        except PlaywrightTimeout:

            print(f"Timeout loading {url}")

        #
        # Government websites often keep making
        # background AJAX calls forever.
        #
        # Instead of waiting for "networkidle",
        # give the page a short time to finish rendering.
        #

        page.wait_for_timeout(2500)

        #
        # Scroll once to trigger lazy loading.
        #

        page.evaluate("""

            window.scrollTo(
                0,
                document.body.scrollHeight
            );

        """)

        page.wait_for_timeout(1000)

        page.evaluate("""

            window.scrollTo(
                0,
                0
            );

        """)

        page.wait_for_timeout(500)

        return
    

# ==========================================================
# DOM Cleaner
# ==========================================================

# ==========================================================
# DOM Cleaner
# ==========================================================

class DOMCleaner:

    """
    Removes navigation, footer and other layout elements
    so only the page content remains.
    """

    def __init__(self, browser):

        self.page = browser.page

    # ------------------------------------------------------

    def clean(self):

        self.page.evaluate("""

        () => {

            const selectors = [

                // HTML5
                "header",
                "footer",
                "nav",
                "aside",

                // Bootstrap
                ".navbar",
                ".navbar-default",
                ".navbar-fixed-top",
                ".navbar-nav",
                ".breadcrumb",

                // Menus
                ".menu",
                ".leftmenu",
                ".rightmenu",
                ".sidebar",
                ".top-menu",
                ".bottom-menu",
                ".dropdown",
                ".dropdown-menu",

                // Utility
                ".footer",
                ".header",
                ".social",
                ".share",
                ".copyright",
                ".quick-links",
                ".language",
                ".language-switch",
                ".translate",
                ".search",
                ".print",

                // Popups
                ".modal",
                ".toast",
                ".offcanvas",
                ".cookie",

                // Government websites often use these
                "#header",
                "#footer",
                "#navbar",
                "#menu"

            ];

            selectors.forEach(selector => {

                document.querySelectorAll(selector).forEach(el => {

                    el.remove();

                });

            });

        }

        """)

    
    # ==========================================================
# Accordion Expander
# ==========================================================

class AccordionExpander:

    """
    Opens every collapsed accordion.

    Safe to call multiple times.
    """

    def __init__(self, browser):

        self.page = browser.page

    # ------------------------------------------------------

    def expand(self):

        page = self.page

        selectors = [

            "[data-bs-toggle='collapse']",

            "[data-toggle='collapse']",

            ".accordion-button",

            ".panel-title",

            ".panel-heading",

            ".collapse-toggle",

            ".faq-question",

            ".faq-title"

        ]

        clicked = 0

        for selector in selectors:

            try:

                elements = page.locator(selector)

                count = elements.count()

                for i in range(count):

                    try:

                        element = elements.nth(i)

                        element.click(timeout=500)

                        page.wait_for_timeout(300)

                        clicked += 1

                    except:

                        pass

            except:

                pass

        print(f"Expanded {clicked} accordion elements")

# ==========================================================
# Tab Explorer
# ==========================================================

class TabExplorer:

    """
    Click every Bootstrap / JS tab.

    After each click the DOM changes.

    The final page will therefore contain
    every document link revealed by tabs.
    """

    def __init__(self, browser):

        self.page = browser.page

    # ------------------------------------------------------

    def click_all(self):

        page = self.page

        selectors = [

            "[role='tab']",

            ".nav-link",

            ".nav-tabs a",

            ".nav-tabs button",

            ".tab",

            ".tablinks",

            ".tabs a",

            ".tabs button"

        ]

        clicked = 0

        visited = set()

        for selector in selectors:

            try:

                tabs = page.locator(selector)

                count = tabs.count()

                for i in range(count):

                    try:

                        tab = tabs.nth(i)

                        text = tab.inner_text().strip()

                        if text in visited:

                            continue

                        visited.add(text)

                        tab.click(timeout=1000)

                        page.wait_for_timeout(1200)

                        clicked += 1

                    except:

                        pass

            except:

                pass

        print(f"Visited {clicked} tabs")       


        # ==========================================================
# Document Extractor
# ==========================================================

class DocumentExtractor:

    """
    Extract every downloadable document
    from the CURRENT DOM.
    """


    # ------------------------------------------------------

    def extract(self, browser):

        html = browser.page.content()

        soup = BeautifulSoup(

            html,

            "lxml"

        )

        documents = {}

        for a in soup.find_all("a", href=True):

            href = normalize_url(

                a["href"]

            )

            if not is_document(href):
                continue

            if is_image(href):
                continue

            if is_hindi(href):
                continue

            en = a.find("en")

            if en:

                title = en.get_text(strip=True)

            else:

                title = a.get_text(

                    " ",

                    strip=True

                )

            if not title:

                title = href.split("/")[-1]

            documents[href] = {

                "title": title,

                "url": href,

                "type": get_document_type(href)

            }

        return list(

            documents.values()

        ) 
    

    # ==========================================================
# Asset Builder
# ==========================================================

class AssetBuilder:

    """
    Converts extracted documents
    into KnowledgeAssets.
    """

    @staticmethod

    def build(

        documents,

        hierarchy

    ):

        assets = []

        for document in documents:

            assets.append(

                KnowledgeAsset(

                    title=document["title"],

                    url=document["url"],

                    hierarchy=hierarchy,

                    asset_type=document["type"],

                    downloaded=False

                )

            )

        return assets
    

    # ==========================================================
# Playwright Document Collector
# ==========================================================

class PlaywrightDocumentCollector:

    def __init__(self):

        self.browser = BrowserManager()

        self.browser.start()

        self.renderer = PageRenderer(

            self.browser

        )

        self.cleaner = DOMCleaner(

            self.browser

        )

        self.accordions = AccordionExpander(

            self.browser

        )

        self.extractor = DocumentExtractor()

    # ------------------------------------------------------

    def collect_from_page(

        self,

        page_url,

        hierarchy

    ):

        self.renderer.render(

            page_url

        )

        self.cleaner.clean()

        self.accordions.expand()

        #
        # Collect default page
        #

        documents = {}

        for document in self.extractor.extract(

            self.browser

        ):

            documents[

                document["url"]

            ] = document

        #
        # Visit every tab one-by-one
        #

        page = self.browser.page

        selectors = [

            "[role='tab']",

            ".nav-link",

            ".nav-tabs a",

            ".nav-tabs button",

            ".tab",

            ".tablinks",

            ".tabs a",

            ".tabs button"

        ]

        visited = set()

        for selector in selectors:

            try:

                tabs = page.locator(

                    selector

                )

                count = tabs.count()

                for i in range(count):

                    try:

                        tab = tabs.nth(i)

                        text = tab.inner_text().strip()

                        if text in visited:

                            continue

                        visited.add(text)

                        tab.click(

                            timeout=1500

                        )

                        page.wait_for_timeout(

                            1200

                        )

                        self.accordions.expand()

                        for document in self.extractor.extract(

                            self.browser

                        ):

                            documents[

                                document["url"]

                            ] = document

                    except:

                        pass

            except:

                pass

        return AssetBuilder.build(

            list(

                documents.values()

            ),

            hierarchy

        )

    # ------------------------------------------------------

    def close(self):

        self.browser.stop()