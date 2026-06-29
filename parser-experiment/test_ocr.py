import fitz  # PyMuPDF
import easyocr

# -----------------------------
# CONFIG
# -----------------------------
PDF_FILE = "cgtmse-TReDS Cicular 262.pdf"

# -----------------------------
# LOAD OCR MODEL
# -----------------------------
print("Loading EasyOCR model...")
reader = easyocr.Reader(['en'], gpu=False)

# -----------------------------
# OPEN PDF
# -----------------------------
pdf = fitz.open(PDF_FILE)

print(f"\nPDF has {len(pdf)} pages.\n")

all_text = ""

# -----------------------------
# OCR EACH PAGE
# -----------------------------
for page_num in range(len(pdf)):
    print(f"Processing page {page_num + 1}...")

    page = pdf.load_page(page_num)

    # Convert PDF page to high-resolution image
    pix = page.get_pixmap(matrix=fitz.Matrix(3, 3))

    # Convert image to bytes
    img_bytes = pix.tobytes("png")

    # OCR
    result = reader.readtext(img_bytes, detail=0)

    page_text = "\n".join(result)

    print("-" * 60)
    print(page_text[:500])  # Show first 500 characters
    print("-" * 60)

    all_text += page_text + "\n\n"

# -----------------------------
# SUMMARY
# -----------------------------
print("\n==============================")
print("Total characters extracted:", len(all_text))
print("==============================")

# Save extracted text
with open("ocr_output.txt", "w", encoding="utf-8") as f:
    f.write(all_text)

print("\nSaved extracted text to ocr_output.txt")