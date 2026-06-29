import fitz

pdf = fitz.open("CGTMSE-AR-2024-25-english.pdf")

text = ""

for page in pdf:
    page_text = page.get_text()
    text += page_text

print("=" * 60)
print("Characters extracted:", len(text))
print("=" * 60)

print(text[:3000])