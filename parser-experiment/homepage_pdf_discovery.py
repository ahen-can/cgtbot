import requests
from bs4 import BeautifulSoup

URL = "https://www.cgtmse.in/Home"

response = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)

response.raise_for_status()

soup = BeautifulSoup(response.text, "lxml")

pdfs = set()

for a in soup.find_all("a", href=True):

    href = a["href"].strip()

    if "Default/ViewFile" in href:
        pdfs.add(href)

print("=" * 60)
print(f"Found {len(pdfs)} unique document links")
print("=" * 60)

for pdf in sorted(pdfs):
    print(pdf)