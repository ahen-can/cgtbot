"""One-shot script to parse the 23 missing documents."""
from __future__ import annotations

import json
import os
import re
import sys

HINDI = re.compile(r"[ऀ-ॿ]")
MOJIBAKE = re.compile(r"(?:à¤|à¥|â‚|Ã)")


def download_if_missing(entries: list[dict]) -> None:
    import requests

    pdf_dir = os.path.join("data", "documents", "pdf")
    os.makedirs(pdf_dir, exist_ok=True)

    for entry in entries:
        path = entry.get("local_path", "")
        if path and os.path.exists(path) and os.path.getsize(path) > 100:
            continue

        url = entry["url"]
        title = entry.get("title", "unknown")
        print(f"  Downloading: {title[:55]}...")
        try:
            resp = requests.get(url, timeout=30)
            if resp.status_code != 200 or len(resp.content) < 100:
                preview = resp.content[:50].decode("utf-8", errors="ignore")
                print(f"    Failed: HTTP {resp.status_code} / {preview[:40]}")
                continue

            safe_name = re.sub(r'[<>:"/\\|?*]', "_", os.path.basename(path or title))
            if not safe_name.lower().endswith(".pdf"):
                safe_name += ".pdf"
            out_path = os.path.join(pdf_dir, safe_name)
            with open(out_path, "wb") as f:
                f.write(resp.content)
            entry["local_path"] = out_path
            print(f"    OK {len(resp.content)} bytes -> {safe_name}")
        except Exception as e:
            print(f"    Error: {e}")


def parse_bilingual_pdfs(entries: list[dict]) -> None:
    import pdfplumber

    download_if_missing(entries)
    os.makedirs(os.path.join("parsed", "pdf"), exist_ok=True)
    for entry in entries:
        path = entry["local_path"]
        if not os.path.exists(path):
            print(f"  MISSING: {path}")
            continue

        with pdfplumber.open(path) as pdf:
            all_text: list[str] = []
            for page in pdf.pages:
                text = page.extract_text() or ""
                for line in text.splitlines():
                    stripped = line.strip()
                    if not stripped:
                        continue
                    hindi_chars = len(HINDI.findall(stripped))
                    if len(stripped) > 0 and hindi_chars / len(stripped) > 0.3:
                        continue
                    if MOJIBAKE.search(stripped):
                        continue
                    all_text.append(stripped)

        final = "\n".join(all_text).strip()
        stem = os.path.splitext(os.path.basename(path))[0]
        out_path = os.path.join("parsed", "pdf", stem + ".txt")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(final)
        print(f"  PDF OK {len(final):5d} chars | {stem[:55]}")


def parse_office_docs(entries: list[dict]) -> None:
    from docx import Document as DocxDocument
    from openpyxl import load_workbook

    os.makedirs(os.path.join("parsed", "docx"), exist_ok=True)
    os.makedirs(os.path.join("parsed", "xlsx"), exist_ok=True)

    for entry in entries:
        path = entry["local_path"]
        atype = entry["asset_type"]

        if not os.path.exists(path):
            print(f"  MISSING: {path}")
            continue

        if atype == "doc":
            print(f"  SKIP .doc: {entry['title'][:50]}")
            continue

        stem = os.path.splitext(os.path.basename(path))[0]

        if atype == "docx":
            try:
                doc = DocxDocument(path)
                parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
                for table in doc.tables:
                    for row in table.rows:
                        cells = [cell.text.strip() for cell in row.cells]
                        row_text = " | ".join(c for c in cells if c)
                        if row_text.strip(" |"):
                            parts.append(row_text)
                text = "\n".join(parts)
                out = os.path.join("parsed", "docx", stem + ".txt")
                with open(out, "w", encoding="utf-8") as f:
                    f.write(text)
                print(f"  DOCX OK {len(text):6d} chars | {stem[:50]}")
            except Exception as e:
                print(f"  DOCX ERR | {e!s:.50} | {stem[:40]}")

        elif atype == "xlsx":
            try:
                wb = load_workbook(path, data_only=True)
                parts: list[str] = []
                for sheet_name in wb.sheetnames:
                    ws = wb[sheet_name]
                    parts.append(f"Sheet: {sheet_name}")
                    for row in ws.iter_rows(values_only=True):
                        cells = [str(c).strip() if c is not None else "" for c in row]
                        row_text = " | ".join(c for c in cells if c)
                        if row_text:
                            parts.append(row_text)
                text = "\n".join(parts)
                out = os.path.join("parsed", "xlsx", stem + ".txt")
                with open(out, "w", encoding="utf-8") as f:
                    f.write(text)
                print(f"  XLSX OK {len(text):6d} chars | {stem[:50]}")
            except Exception as e:
                print(f"  XLSX ERR | {e!s:.50} | {stem[:40]}")


def redownload_missing(entries: list[dict]) -> None:
    import requests

    os.makedirs(os.path.join("data", "documents", "pdf"), exist_ok=True)
    for entry in entries:
        url = entry["url"]
        title = entry["title"]
        print(f"  Downloading: {title[:50]}...")

        try:
            resp = requests.get(url, timeout=30)
            if resp.status_code != 200:
                print(f"    HTTP {resp.status_code}")
                continue
            if len(resp.content) < 100:
                content_preview = resp.content[:50].decode("utf-8", errors="ignore")
                if "Not Found" in content_preview or "Error" in content_preview:
                    print(f"    Server returned: {content_preview}")
                    continue

            safe_name = re.sub(r'[<>:"/\\|?*]', "_", title)[:80] + ".pdf"
            out_path = os.path.join("data", "documents", "pdf", safe_name)
            with open(out_path, "wb") as f:
                f.write(resp.content)
            print(f"    OK {len(resp.content)} bytes -> {out_path}")

            # Try to parse immediately
            import pdfplumber
            try:
                with pdfplumber.open(out_path) as pdf:
                    all_text: list[str] = []
                    for page in pdf.pages:
                        text = page.extract_text() or ""
                        for line in text.splitlines():
                            stripped = line.strip()
                            if not stripped:
                                continue
                            hindi_chars = len(HINDI.findall(stripped))
                            if len(stripped) > 0 and hindi_chars / len(stripped) > 0.3:
                                continue
                            all_text.append(stripped)
                    final = "\n".join(all_text).strip()
                    if final:
                        stem = os.path.splitext(safe_name)[0]
                        parsed_path = os.path.join("parsed", "pdf", stem + ".txt")
                        with open(parsed_path, "w", encoding="utf-8") as f:
                            f.write(final)
                        print(f"    Parsed {len(final)} chars")
                    else:
                        print(f"    No text extracted (may need OCR)")
            except Exception as e:
                print(f"    Parse error: {e}")
        except Exception as e:
            print(f"    Download error: {e}")


def main() -> None:
    with open("unparsed_documents.json", "r", encoding="utf-8") as f:
        report = json.load(f)

    print("=== Parsing bilingual PDFs (10) ===")
    parse_bilingual_pdfs(report["bilingual_pdfs_extract_english"])

    print("\n=== Parsing office docs (9) ===")
    parse_office_docs(report["office_docs_no_parser"])

    print("\n=== Re-downloading missing circulars (4) ===")
    redownload_missing(report["re_download_needed"])

    print("\nDone! Now re-run build_corpus.py to regenerate documents.jsonl and chunks.jsonl")


if __name__ == "__main__":
    main()
