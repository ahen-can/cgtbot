from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path


SECTION_HEADING_PATTERNS = [
    re.compile(r"^\d+[\.\)]\s+[A-Z]"),
    re.compile(r"^[IVXLC]+\.\s+[A-Z]"),
    re.compile(r"^[A-Z][A-Z0-9\s\-\(\)&,/]{6,}$"),
]


@dataclass
class ChunkConfig:
    target_chars: int
    overlap_chars: int


class Chunker:
    def __init__(self, documents_path: str = "artifacts/documents.jsonl", output_dir: str = "artifacts") -> None:
        self.documents_path = Path(documents_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run(self) -> Path:
        documents = self._load_documents()
        chunk_path = self.output_dir / "chunks.jsonl"

        with open(chunk_path, "w", encoding="utf-8") as handle:
            for document in documents:
                text = self._read_text(document.get("clean_text_path") or document.get("parsed_text_path"))
                if not text:
                    continue
                sections = self._split_sections(text)
                config = self._config_for(document["document_family"])
                chunk_index = 1

                for section_title, section_text in sections:
                    for chunk in self._window_text(section_text, config):
                        chunk_record = {
                            "chunk_id": f"{document['doc_id']}_chunk_{chunk_index:03d}",
                            "doc_id": document["doc_id"],
                            "chunk_type": "section" if section_title else "window",
                            "section_title": section_title,
                            "token_estimate": max(1, len(chunk) // 4),
                            "char_count": len(chunk),
                            "text": chunk,
                            "contains_table": self._looks_table_like(chunk),
                            "contains_dates": bool(re.search(r"\b20\d{2}\b", chunk)),
                            "contains_amounts": bool(re.search(r"\b\d+(?:\.\d+)?\s*(?:crore|lakh|%)\b", chunk, re.IGNORECASE)),
                            "is_anchor_chunk": False,
                            "document_family": document["document_family"],
                            "document_date": document["document_date"],
                            "effective_date": document["effective_date"],
                            "priority_band": document["priority_band"],
                            "retrieval_weight": document["retrieval_weight"],
                            "source_url": document["source_url"],
                            "normalized_title": document["normalized_title"],
                        }
                        handle.write(json.dumps(chunk_record, ensure_ascii=False) + "\n")
                        chunk_index += 1

                    if section_title:
                        anchor = self._build_anchor(document, section_title, section_text)
                        if anchor:
                            anchor["chunk_id"] = f"{document['doc_id']}_chunk_{chunk_index:03d}"
                            handle.write(json.dumps(anchor, ensure_ascii=False) + "\n")
                            chunk_index += 1

        return chunk_path

    def _load_documents(self) -> list[dict]:
        rows = []
        with open(self.documents_path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
        return rows

    def _read_text(self, path: str | None) -> str:
        if not path:
            return ""
        file_path = Path(path)
        if not file_path.exists():
            return ""
        return file_path.read_text(encoding="utf-8", errors="ignore")

    def _split_sections(self, text: str) -> list[tuple[str | None, str]]:
        lines = [line.rstrip() for line in text.splitlines()]
        sections: list[tuple[str | None, list[str]]] = []
        current_title: str | None = None
        current_lines: list[str] = []

        for line in lines:
            if not line.strip():
                current_lines.append("")
                continue
            if self._is_heading(line):
                if current_lines:
                    sections.append((current_title, current_lines))
                current_title = self._clean_heading(line)
                current_lines = []
                continue
            current_lines.append(line)

        if current_lines:
            sections.append((current_title, current_lines))

        return [(title, "\n".join(chunk).strip()) for title, chunk in sections if "\n".join(chunk).strip()]

    def _is_heading(self, line: str) -> bool:
        stripped = line.strip()
        if len(stripped) > 140:
            return False
        return any(pattern.match(stripped) for pattern in SECTION_HEADING_PATTERNS)

    def _clean_heading(self, line: str) -> str:
        return re.sub(r"\s+", " ", line.strip())

    def _config_for(self, family: str) -> ChunkConfig:
        if family == "annual_report":
            return ChunkConfig(target_chars=4200, overlap_chars=500)
        if family == "faq":
            return ChunkConfig(target_chars=1800, overlap_chars=0)
        if family == "circular":
            return ChunkConfig(target_chars=2600, overlap_chars=350)
        return ChunkConfig(target_chars=3200, overlap_chars=400)

    def _window_text(self, text: str, config: ChunkConfig) -> list[str]:
        if len(text) <= config.target_chars:
            return [text.strip()]

        chunks = []
        start = 0
        while start < len(text):
            end = min(len(text), start + config.target_chars)
            if end < len(text):
                split = text.rfind("\n", start, end)
                if split == -1 or split <= start + (config.target_chars // 2):
                    split = text.rfind(" ", start, end)
                if split > start:
                    end = split

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            if end >= len(text):
                break
            start = max(end - config.overlap_chars, start + 1)

        return chunks

    def _build_anchor(self, document: dict, section_title: str, section_text: str) -> dict | None:
        lines = [line.strip() for line in section_text.splitlines() if line.strip()]
        if not lines:
            return None
        anchor_lines = lines[:5]
        anchor_text = (
            f"Document: {document['normalized_title']}\n"
            f"Family: {document['document_family']}\n"
            f"Section: {section_title}\n"
            f"Summary Points:\n- " + "\n- ".join(anchor_lines[:4])
        )
        return {
            "doc_id": document["doc_id"],
            "chunk_type": "anchor",
            "section_title": section_title,
            "token_estimate": max(1, len(anchor_text) // 4),
            "char_count": len(anchor_text),
            "text": anchor_text,
            "contains_table": self._looks_table_like(section_text),
            "contains_dates": bool(re.search(r"\b20\d{2}\b", section_text)),
            "contains_amounts": bool(re.search(r"\b\d+(?:\.\d+)?\s*(?:crore|lakh|%)\b", section_text, re.IGNORECASE)),
            "is_anchor_chunk": True,
            "document_family": document["document_family"],
            "document_date": document["document_date"],
            "effective_date": document["effective_date"],
            "priority_band": document["priority_band"],
            "retrieval_weight": document["retrieval_weight"] + 0.05,
            "source_url": document["source_url"],
            "normalized_title": document["normalized_title"],
        }

    def _looks_table_like(self, text: str) -> bool:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        score = 0
        for line in lines[:25]:
            if len(re.findall(r"\d+(?:\.\d+)?", line)) >= 3:
                score += 1
            if re.search(r"\bslab\b|\brate\b|\bcoverage\b|\bfee\b", line, re.IGNORECASE):
                score += 1
        return score >= 3
