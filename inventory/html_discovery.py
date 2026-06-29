import requests

from bs4 import BeautifulSoup


def get_page(url):

    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    response.raise_for_status()

    return BeautifulSoup(response.text, "lxml")


def find_pdf_links(soup):

    pdfs = []

    for a in soup.find_all("a", href=True):

        href = a["href"]

        if ".pdf" in href.lower() or "viewfile" in href.lower():

            pdfs.append(href)

    return pdfs