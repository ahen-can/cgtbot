import requests
from bs4 import BeautifulSoup

URL = "https://www.cgtmse.in/Home/VS/17"

response = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)

response.raise_for_status()

soup = BeautifulSoup(response.text, "lxml")

links = set()

for a in soup.find_all("a", href=True):

    href = a["href"].strip()

    if "Default/ViewFile" in href:
        links.add(href)

print("=" * 60)
print(f"Found {len(links)} document links")
print("=" * 60)

for link in sorted(links):
    print(link)