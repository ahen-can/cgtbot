"""from pathlib import Path

import pdfplumber


class PDFParser:

    def __init__(self):

        self.output_folder = Path("parsed/pdf")
        self.output_folder.mkdir(parents=True, exist_ok=True)

    def extract_text(self, pdf_path):

        text = ""

        with pdfplumber.open(pdf_path) as pdf:

            for page in pdf.pages:

                page_text = page.extract_text()

                if page_text:

                    text += page_text
                    text += "\n\n"

        return text

    def parse(self, asset):

        pdf_path = asset["local_path"]

        text = self.extract_text(pdf_path)

        outfile = (
            self.output_folder /
            (Path(pdf_path).stem + ".txt")
        )

        outfile.write_text(
            text,
            encoding="utf-8"
        )

        print(
            f"{Path(pdf_path).name} -> "
            f"{len(text)} chars"
        )

        """


"""
from pathlib import Path

import fitz
import pdfplumber
import easyocr
import numpy as np
import cv2


class PDFParser:

    def __init__(self):

        self.output_folder = Path("parsed/pdf")
        self.output_folder.mkdir(parents=True, exist_ok=True)

        print("Loading OCR model...")
        self.reader = easyocr.Reader(["en"], gpu=False)

    # ---------------------------------------------------------

    def extract_pdf_text(self, pdf_path):

        text = ""

        with pdfplumber.open(pdf_path) as pdf:

            for page in pdf.pages:

                page_text = page.extract_text()

                if page_text:
                    text += page_text
                    text += "\n\n"

        return text

    # ---------------------------------------------------------

    def ocr_pdf(self, pdf_path):

        print(f"OCR -> {Path(pdf_path).name}")

        doc = fitz.open(pdf_path)

        text = ""

        for page in doc:

            pix = page.get_pixmap(
                dpi=300,
                alpha=False
            )

            img = np.frombuffer(
                pix.samples,
                dtype=np.uint8
            ).reshape(
                pix.height,
                pix.width,
                pix.n
            )

            if pix.n == 4:
                img = cv2.cvtColor(
                    img,
                    cv2.COLOR_BGRA2BGR
                )

            results = self.reader.readtext(
                img,
                detail=0,
                paragraph=True
            )

            text += "\n".join(results)
            text += "\n\n"

        doc.close()

        return text

    # ---------------------------------------------------------

    def parse(self, asset):

        pdf_path = asset["local_path"]

        text = self.extract_pdf_text(pdf_path)

        if len(text.strip()) < 3000:

            text = self.ocr_pdf(pdf_path)

        outfile = (
            self.output_folder /
            (Path(pdf_path).stem + ".txt")
        )

        outfile.write_text(
            text,
            encoding="utf-8"
        )

        print(
            f"{Path(pdf_path).name} -> {len(text)} chars"
        )

        """




from pathlib import Path

import fitz
import pdfplumber
import easyocr
import numpy as np
import cv2


class PDFParser:

    def __init__(self):

        self.output_folder = Path("parsed/pdf")
        self.output_folder.mkdir(parents=True, exist_ok=True)

        print("Loading OCR model...")
        self.reader = easyocr.Reader(["en"], gpu=False)

    # ---------------------------------------------------------

    def extract_pdf_text(self, pdf_path):

        text = ""

        with pdfplumber.open(pdf_path) as pdf:

            for page in pdf.pages:

                page_text = page.extract_text()

                if page_text:
                    text += page_text
                    text += "\n\n"

        return text

    # ---------------------------------------------------------

    def ocr_pdf(self, pdf_path):

        print(f"OCR -> {Path(pdf_path).name}")

        doc = fitz.open(pdf_path)

        text = ""

        for page in doc:

            pix = page.get_pixmap(
                dpi=300,
                alpha=False
            )

            img = np.frombuffer(
                pix.samples,
                dtype=np.uint8
            ).reshape(
                pix.height,
                pix.width,
                pix.n
            )

            if pix.n == 4:
                img = cv2.cvtColor(
                    img,
                    cv2.COLOR_BGRA2BGR
                )

            results = self.reader.readtext(
                img,
                detail=0,
                paragraph=True
            )

            text += "\n".join(results)
            text += "\n\n"

        doc.close()

        return text

    # ---------------------------------------------------------

    def parse(self, asset):

        pdf_path = asset["local_path"]

        text = self.extract_pdf_text(pdf_path)

        # Only OCR if absolutely no text was extracted
        if len(text.strip()) < 100:

            text = self.ocr_pdf(pdf_path)

        outfile = (
            self.output_folder /
            (Path(pdf_path).stem + ".txt")
        )

        outfile.write_text(
            text,
            encoding="utf-8"
        )

        print(
            f"{Path(pdf_path).name} -> {len(text)} chars"
        )