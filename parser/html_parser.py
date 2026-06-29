from pathlib import Path

from bs4 import BeautifulSoup


class HTMLParser:

    def __init__(self):

        self.output_folder = Path("parsed/html")
        self.output_folder.mkdir(parents=True, exist_ok=True)

    def parse(self, html_path):

        with open(
            html_path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as f:

            html = f.read()

        soup = BeautifulSoup(html, "lxml")

        for tag in soup([
            "script",
            "style",
            "noscript",
            "header",
            "footer",
            "nav"
        ]):
            tag.decompose()

        text = " ".join(soup.stripped_strings)

        text = " ".join(soup.stripped_strings)

        text = " ".join(text.split())

        outfile = (
            self.output_folder /
            (Path(html_path).stem + ".txt")
        )

        outfile.write_text(
            text,
            encoding="utf-8"
        )

