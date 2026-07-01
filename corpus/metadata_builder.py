from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

from bs4 import BeautifulSoup


MONTH_PATTERN = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
    r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?"
)

DATE_PATTERNS = [
    re.compile(
        rf"\b(?P<month>{MONTH_PATTERN})\s+"
        r"(?P<day>\d{1,2})(?:st|nd|rd|th)?"
        r",?\s*(?P<year>20\d{2}|19\d{2})\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+"
        rf"(?P<month>{MONTH_PATTERN})"
        r",?\s*(?P<year>20\d{2}|19\d{2})\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?P<day>\d{1,2})[/-](?P<month>\d{1,2})[/-](?P<year>20\d{2}|19\d{2})\b"
    ),
]

CURRENT_DATE_HINTS = [re.compile(r"updated as on (?P<date>[^.\n]+)", re.IGNORECASE)]

EFFECTIVE_DATE_HINTS = [
    re.compile(r"applicable(?: to all.*?|)\s+on or after (?P<date>[^.\n]+)", re.IGNORECASE),
    re.compile(r"come into effect from (?P<date>[^.\n]+)", re.IGNORECASE),
    re.compile(r"shall come into effect from (?P<date>[^.\n]+)", re.IGNORECASE),
]

HINDI_TEXT_PATTERN = re.compile(r"[\u0900-\u097F]")
PAGE_MARKER_PATTERN = re.compile(r"\bpg\.\s*\d+\b", re.IGNORECASE)
FY_PATTERN = re.compile(r"\b(20\d{2})[-–](\d{2,4})\b")
CIRCULAR_NUMBER_PATTERN = re.compile(r"\bcircular\s*(?:no\.?|number)?\s*[:.-]?\s*(\d{1,4}[A-Z]?)", re.IGNORECASE)
COMPOUND_CIRCULAR_PATTERN = re.compile(
    r"\bcircular\s*(?:no\.?|number)?\s*[:.-]?\s*(\d{2,4})(?=20\d{2}[-–]\d{2,4})",
    re.IGNORECASE,
)
MOJIBAKE_PATTERN = re.compile(r"(?:à¤|à¥|â‚|Ã)")


HIGH_PRIORITY_FAMILIES = {
    "scheme_document",
    "circular",
    "faq",
    "html_page",
    "guideline",
    "mli_list",
}


@dataclass
class DocumentRecord:
    doc_id: str
    source_url: str
    local_path: str
    parsed_text_path: str | None
    clean_text_path: str | None
    source_title: str
    normalized_title: str
    html_title: str | None
    language: str
    asset_type: str
    document_family: str
    scheme_codes: list[str]
    circular_number: str | None
    financial_year: str | None
    document_date: str | None
    document_date_source: str | None
    effective_date: str | None
    effective_date_source: str | None
    title_date_text: str | None
    corpus_observed_at: str | None
    build_date: str
    hierarchy: list[str]
    page_count: int | None
    has_tables: bool
    is_current_candidate: bool
    is_historical: bool
    is_superseded: bool
    applicability_scope: list[str]
    audience: list[str]
    priority_band: str
    retrieval_weight: float
    status: str
    manual_review_needed: bool
    review_reasons: list[str] = field(default_factory=list)
    notes: str | None = None


class MetadataBuilder:
    def __init__(
        self,
        manifest_path: str = "manifest.json",
        output_dir: str = "artifacts",
        build_date: date | None = None,
    ) -> None:
        self.manifest_path = Path(manifest_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.clean_text_dir = self.output_dir / "clean_text"
        self.clean_text_dir.mkdir(parents=True, exist_ok=True)
        self.build_date = (build_date or date.today()).isoformat()

    def run(self) -> tuple[Path, Path]:
        manifest = self._load_manifest()
        records = [self._build_document(index, asset) for index, asset in enumerate(manifest, start=1)]

        documents_path = self.output_dir / "documents.jsonl"
        review_path = self.output_dir / "review_queue.jsonl"

        self._write_jsonl(documents_path, (asdict(record) for record in records))
        self._write_jsonl(review_path, (asdict(record) for record in records if record.manual_review_needed))

        summary = {
            "build_date": self.build_date,
            "document_count": len(records),
            "review_count": sum(1 for record in records if record.manual_review_needed),
            "family_counts": self._count_by(records, "document_family"),
            "priority_counts": self._count_by(records, "priority_band"),
        }

        with open(self.output_dir / "documents_summary.json", "w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2, ensure_ascii=False)

        return documents_path, review_path

    def _load_manifest(self) -> list[dict]:
        with open(self.manifest_path, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def _build_document(self, index: int, asset: dict) -> DocumentRecord:
        local_path = Path(asset["local_path"])
        parsed_path = self._parsed_path_for(asset, local_path)
        parsed_text = self._read_text(parsed_path) if parsed_path else ""
        html_title = self._extract_html_title(local_path) if asset["asset_type"] == "html" and local_path.exists() else None
        clean_text, clean_text_path = self._build_clean_text(index, asset, local_path, parsed_text)

        source_title = asset["title"].strip() if asset.get("title") else local_path.stem
        normalized_title = self._normalize_title(source_title, html_title, clean_text, asset)
        document_family = self._classify_document(asset, normalized_title, clean_text)
        scheme_codes = self._extract_scheme_codes(normalized_title, asset["hierarchy"], clean_text, document_family)
        circular_number = self._extract_circular_number(normalized_title, clean_text)
        financial_year = self._extract_financial_year(normalized_title, clean_text)

        document_date, document_date_source, title_date_text = self._extract_document_date(
            document_family=document_family,
            source_title=source_title,
            normalized_title=normalized_title,
            clean_text=clean_text,
            html_title=html_title,
            local_path=local_path,
        )
        effective_date, effective_date_source = self._extract_effective_date(document_family, clean_text, normalized_title)

        page_count = self._estimate_page_count(clean_text, asset["asset_type"])
        has_tables = self._detect_tables(clean_text)
        corpus_observed_at = self._observed_at(local_path, parsed_path)

        is_historical = self._is_historical(document_family, normalized_title, clean_text)
        is_current_candidate = self._is_current_candidate(document_family, normalized_title, document_date, effective_date)
        is_superseded = self._looks_superseded(normalized_title, clean_text)
        priority_band, retrieval_weight = self._priority(document_family, normalized_title, asset["asset_type"])
        audience = self._audience(document_family, normalized_title, clean_text)
        applicability_scope = self._scope(document_family)

        review_reasons = self._review_reasons(
            asset=asset,
            normalized_title=normalized_title,
            document_family=document_family,
            clean_text=clean_text,
            document_date=document_date,
            effective_date=effective_date,
        )

        return DocumentRecord(
            doc_id=f"doc_cgtmse_{index:05d}",
            source_url=asset["url"],
            local_path=str(local_path).replace("/", "\\"),
            parsed_text_path=str(parsed_path).replace("/", "\\") if parsed_path else None,
            clean_text_path=str(clean_text_path).replace("/", "\\") if clean_text_path else None,
            source_title=source_title,
            normalized_title=normalized_title,
            html_title=html_title,
            language="en",
            asset_type=asset["asset_type"],
            document_family=document_family,
            scheme_codes=scheme_codes,
            circular_number=circular_number,
            financial_year=financial_year,
            document_date=document_date,
            document_date_source=document_date_source,
            effective_date=effective_date,
            effective_date_source=effective_date_source,
            title_date_text=title_date_text,
            corpus_observed_at=corpus_observed_at,
            build_date=self.build_date,
            hierarchy=asset.get("hierarchy", []),
            page_count=page_count,
            has_tables=has_tables,
            is_current_candidate=is_current_candidate,
            is_historical=is_historical,
            is_superseded=is_superseded,
            applicability_scope=applicability_scope,
            audience=audience,
            priority_band=priority_band,
            retrieval_weight=retrieval_weight,
            status="needs_review" if review_reasons else "ready",
            manual_review_needed=bool(review_reasons),
            review_reasons=review_reasons,
        )

    def _parsed_path_for(self, asset: dict, local_path: Path) -> Path | None:
        atype = asset["asset_type"]
        if atype == "html":
            candidate = Path("parsed/html") / f"{local_path.stem}.txt"
        elif atype == "pdf":
            candidate = Path("parsed/pdf") / f"{local_path.stem}.txt"
        elif atype in ("docx", "doc"):
            candidate = Path("parsed/docx") / f"{local_path.stem}.txt"
        elif atype in ("xlsx", "xls"):
            candidate = Path("parsed/xlsx") / f"{local_path.stem}.txt"
        else:
            return None
        return candidate if candidate.exists() else None

    def _read_text(self, path: Path | None) -> str:
        if not path or not path.exists():
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")

    def _extract_html_title(self, html_path: Path) -> str | None:
        try:
            html = html_path.read_text(encoding="utf-8", errors="ignore")
            soup = BeautifulSoup(html, "html.parser")
            title = soup.title.get_text(" ", strip=True) if soup.title else ""
            return self._strip_hindi_noise(title) or None
        except Exception:
            return None

    def _build_clean_text(
        self,
        index: int,
        asset: dict,
        local_path: Path,
        parsed_text: str,
    ) -> tuple[str, Path | None]:
        family_dir = self.clean_text_dir / asset["asset_type"]
        family_dir.mkdir(parents=True, exist_ok=True)

        if asset["asset_type"] == "html" and local_path.exists():
            text = self._clean_html_text(local_path)
        else:
            text = self._clean_generic_text(parsed_text)

        if not text:
            return "", None

        clean_path = family_dir / f"{local_path.stem}.txt"
        clean_path.write_text(text, encoding="utf-8")
        return text, clean_path

    def _clean_html_text(self, html_path: Path) -> str:
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(html, "html.parser")

        for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
            tag.decompose()

        for node in soup.select(".leftBar, #cssmenu, .breadcrumb, .footer"):
            node.decompose()

        content = soup.select_one("div.bgChangescolor") or soup.body or soup
        title = self._extract_html_title(html_path)

        text = content.get_text("\n", strip=True)
        lines = self._clean_text_lines(text.splitlines())

        if title:
            lines.insert(0, title)

        return "\n".join(lines).strip()

    def _clean_generic_text(self, text: str) -> str:
        return "\n".join(self._clean_text_lines(text.splitlines())).strip()

    def _clean_text_lines(self, lines: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen = set()

        for raw_line in lines:
            line = re.sub(r"\s+", " ", raw_line).strip()
            if not line:
                continue
            if HINDI_TEXT_PATTERN.search(line):
                continue
            if self._is_mojibake_heavy(line):
                continue
            lowered = line.lower()
            if lowered in {"home", "contact us", "members login", "english"}:
                continue
            if line in seen:
                continue
            seen.add(line)
            cleaned.append(line)

        return cleaned

    def _normalize_title(self, source_title: str, html_title: str | None, clean_text: str, asset: dict) -> str:
        filename_title = Path(asset["local_path"]).stem
        candidates = [html_title, source_title, filename_title, asset["local_path"]]
        title = next((value for value in candidates if value), source_title)
        title = Path(title).stem if title.lower().endswith((".html", ".pdf", ".doc", ".docx", ".xls", ".xlsx")) else title
        title = title.replace("_", " ")
        title = re.sub(r"\s+", " ", title).strip(" -")
        title = self._strip_hindi_noise(title)

        if title.isdigit() and html_title:
            title = html_title

        if title.lower() in {"view", "document", "scheme document", "cgtmse"}:
            filename_candidate = self._strip_numeric_prefix(filename_title)
            if filename_candidate and not filename_candidate.isdigit():
                title = filename_candidate

        if title.upper() in {"HTML", "HOME"} and html_title:
            title = html_title

        if asset["asset_type"] == "html" and html_title:
            html_specific = html_title.replace("CGTMSE:", "").strip()
            if html_specific:
                title = html_specific

        if len(title) < 8 and clean_text:
            first_line = next((line.strip() for line in clean_text.splitlines() if line.strip()), "")
            if first_line and len(first_line) < 180:
                title = first_line.title() if first_line.isupper() else first_line

        generic_titles = {
            "scheme document",
            "fee structure",
            "faq",
            "faqs",
            "list of mli",
            "list of documents for registration",
        }
        if title.lower() in generic_titles:
            context = self._best_context_label(asset.get("hierarchy", []))
            if context:
                title = f"{context} - {title}"

        if asset["asset_type"] == "html":
            title = title.replace("CGTMSE:", "").strip()

        return re.sub(r"\s+", " ", title).strip()

    def _classify_document(self, asset: dict, normalized_title: str, clean_text: str) -> str:
        title = normalized_title.lower()
        hierarchy = " ".join(asset.get("hierarchy", [])).lower()
        local_stem = Path(asset.get("local_path", "")).stem.lower()
        combined = f"{title} {hierarchy} {local_stem}"

        # Tender/RFP/empanelment must be checked before scheme_document, since
        # tender titles routinely mention "CGS II" / "scheme" in passing
        # (e.g. "...Risk based Pricing Framework under CGS II Scheme" is a
        # tender for rating-agency empanelment, not a scheme document).
        if re.search(r"\btender\b|\brfp\b|\bbid\b|request for (proposal|empanelment)|\brfe\b|corrigendum", combined):
            return "tender_or_rfp"
        if "circular" in combined:
            return "circular"
        if (
            "annual report" in combined
            or "annual report" in clean_text[:2000].lower()
            or re.search(r"\bar[\s_-]?20\d{2}([\s_-]?(20)?\d{2})?\b", combined)
        ):
            return "annual_report"
        if "faq" in combined or "frequently asked" in clean_text[:400].lower():
            return "faq"
        if "list of mli" in combined or ("mli" in combined and "list" in combined):
            return "mli_list"
        if "scheme document" in combined or re.search(r"\bcgs[- ]?i\b|\bcgs[- ]?ii\b|\bcgscl\b|\bcgssd\b", combined):
            return "scheme_document"
        if "fee structure" in combined or "guideline" in combined:
            return "guideline"
        if "policy" in combined:
            return "policy"
        if "blog" in combined:
            return "blog"
        if "rti" in combined:
            return "rti"
        if asset["asset_type"] == "html":
            return "html_page"
        return "other"

    def _extract_scheme_codes(
        self,
        normalized_title: str,
        hierarchy: list[str],
        clean_text: str,
        document_family: str,
    ) -> list[str]:
        snippets = [normalized_title, *hierarchy]
        if document_family in {"scheme_document", "circular", "faq", "guideline", "mli_list"}:
            snippets.append(clean_text[:1200])
        combined = " ".join(snippets)
        patterns = {
            "CGS-I": r"\bcgs[-\s]?i\b|credit guarantee schemes? for banks",
            "CGS-II": r"\bcgs[-\s]?ii\b|credit guarantee scheme for nbfc",
            "CGSCL": r"\bcgscl\b|co-lending",
            "CGSSD": r"\bcgssd\b|sub[- ]?debt|subordinate debt",
            "PM SVANIDHI": r"pm\s+s?vanidhi",
            "PM VISHWAKARMA": r"pm\s+vishwakarma",
            "TReDS": r"\btreds\b",
        }
        found = [code for code, pattern in patterns.items() if re.search(pattern, combined, re.IGNORECASE)]
        return sorted(set(found))

    def _extract_circular_number(self, normalized_title: str, clean_text: str) -> str | None:
        for text in (normalized_title, clean_text[:1000]):
            compound = COMPOUND_CIRCULAR_PATTERN.search(text)
            if compound:
                return compound.group(1).upper()
            match = CIRCULAR_NUMBER_PATTERN.search(text)
            if match:
                return match.group(1).upper()
        return None

    def _extract_financial_year(self, normalized_title: str, clean_text: str) -> str | None:
        for text in (normalized_title, clean_text[:800]):
            match = FY_PATTERN.search(text)
            if match:
                start_year = match.group(1)
                end_year = match.group(2)
                if len(end_year) == 2:
                    end_year = f"{start_year[:2]}{end_year}"
                return f"{start_year}-{end_year}"
        return None

    def _extract_document_date(
        self,
        document_family: str,
        source_title: str,
        normalized_title: str,
        clean_text: str,
        html_title: str | None,
        local_path: Path,
    ) -> tuple[str | None, str | None, str | None]:
        if document_family == "scheme_document":
            doc_hint = self._search_hinted_date(clean_text, CURRENT_DATE_HINTS)
            if doc_hint:
                return doc_hint[0], "text_hint", doc_hint[1]

        for zone_name, text in (
            ("title", normalized_title),
            ("source_title", source_title),
            ("filename", self._strip_numeric_prefix(local_path.stem)),
            ("html_title", html_title or ""),
        ):
            if zone_name != "title" and source_title.lower() not in {"view", "scheme document", "faq", "faqs"}:
                continue
            parsed = self._search_first_date(text)
            if parsed:
                return parsed, zone_name, text

        if document_family in {"circular", "annual_report", "policy"}:
            parsed = self._search_first_date(clean_text[:500])
            if parsed:
                return parsed, "text_lead", parsed

        if document_family == "html_page":
            parsed = self._search_first_date(clean_text[:300])
            if parsed:
                return parsed, "text_lead", parsed

        return None, None, None

    def _extract_effective_date(self, document_family: str, clean_text: str, normalized_title: str) -> tuple[str | None, str | None]:
        effect_hint = self._search_hinted_date(clean_text, EFFECTIVE_DATE_HINTS)
        if effect_hint:
            return effect_hint[0], "text_hint"

        if "applicable to all the guarantees approved/ renewed on or after april 01, 2025" in clean_text.lower():
            return "2025-04-01", "text_exact"

        if document_family == "circular":
            title_date = self._search_first_date(normalized_title)
            if title_date:
                return title_date, "title_fallback"

        return None, None

    def _search_hinted_date(self, text: str, patterns: list[re.Pattern[str]]) -> tuple[str, str] | None:
        for pattern in patterns:
            match = pattern.search(text[:4000])
            if not match:
                continue
            date_text = match.group("date").strip(" .:-")
            parsed = self._search_first_date(date_text)
            if parsed:
                return parsed, date_text
        return None

    def _search_first_date(self, text: str) -> str | None:
        if not text:
            return None

        for pattern in DATE_PATTERNS:
            match = pattern.search(text)
            if not match:
                continue
            parsed = self._normalize_date_match(match.groupdict())
            if parsed:
                return parsed
        return None

    def _normalize_date_match(self, parts: dict[str, str]) -> str | None:
        try:
            if parts.get("month", "").isdigit():
                month = int(parts["month"])
            else:
                month = datetime.strptime(parts["month"][:3].title(), "%b").month
            day = int(parts["day"])
            year = int(parts["year"])
            return date(year, month, day).isoformat()
        except Exception:
            return None

    def _estimate_page_count(self, clean_text: str, asset_type: str) -> int | None:
        if asset_type != "pdf" or not clean_text:
            return None
        marker_count = len(PAGE_MARKER_PATTERN.findall(clean_text))
        if marker_count:
            return marker_count
        page_breakish = clean_text.count("\f")
        return page_breakish + 1 if page_breakish else None

    def _detect_tables(self, clean_text: str) -> bool:
        lines = [line.strip() for line in clean_text.splitlines() if line.strip()]
        signals = 0
        for line in lines[:200]:
            if "|" in line or "\t" in line:
                return True
            if len(re.findall(r"\d+(?:\.\d+)?", line)) >= 3:
                signals += 1
            if re.search(r"\bslab\b|\brate\b|\bamount\b|\bcoverage\b|\bguarantee fee\b", line, re.IGNORECASE):
                signals += 1
        return signals >= 4

    def _observed_at(self, local_path: Path, parsed_path: Path | None) -> str | None:
        timestamps = []
        for path in (local_path, parsed_path):
            if path and path.exists():
                timestamps.append(datetime.fromtimestamp(path.stat().st_mtime))
        if not timestamps:
            return None
        return max(timestamps).date().isoformat()

    def _is_historical(self, document_family: str, normalized_title: str, clean_text: str) -> bool:
        if document_family == "annual_report":
            return True
        if re.search(r"\bsince\b|\bhistory\b|\bannual report\b", normalized_title, re.IGNORECASE):
            return True
        return bool(re.search(r"\bearlier known as\b|\bprevious\b", clean_text[:1500], re.IGNORECASE))

    def _is_current_candidate(
        self,
        document_family: str,
        normalized_title: str,
        document_date: str | None,
        effective_date: str | None,
    ) -> bool:
        if document_family in {"scheme_document", "html_page", "faq", "guideline", "mli_list"}:
            return True
        if document_family == "annual_report":
            return document_date is not None
        if document_family == "circular":
            return bool(document_date or effective_date)
        return "latest" in normalized_title.lower()

    def _looks_superseded(self, normalized_title: str, clean_text: str) -> bool:
        combined = f"{normalized_title} {clean_text[:1200]}".lower()
        return any(
            phrase in combined
            for phrase in ("superseded", "withdrawn", "revised circular", "in modification of circular")
        )

    def _priority(self, document_family: str, normalized_title: str, asset_type: str) -> tuple[str, float]:
        title = normalized_title.lower()
        if document_family in HIGH_PRIORITY_FAMILIES:
            return "high", 1.2
        if document_family == "annual_report":
            if re.search(r"2024|2025|2026", title):
                return "high", 1.15
            return "medium", 0.85
        if document_family == "tender_or_rfp":
            return "low", 0.35
        if asset_type == "html":
            return "high", 1.1
        return "medium", 1.0

    def _audience(self, document_family: str, normalized_title: str, clean_text: str) -> list[str]:
        combined = f"{normalized_title} {clean_text[:1200]}".lower()
        audience = {"internal"}
        if "member lending institution" in combined or "mli" in combined or "nbfc" in combined or "bank" in combined:
            audience.add("mli")
        if "borrower" in combined or "entrepreneur" in combined or "street vendor" in combined:
            audience.add("borrower")
        return sorted(audience)

    def _scope(self, document_family: str) -> list[str]:
        if document_family in {"scheme_document", "circular", "guideline", "faq", "html_page", "mli_list"}:
            return ["policy", "operations"]
        if document_family == "annual_report":
            return ["reporting", "research"]
        if document_family == "tender_or_rfp":
            return ["procurement"]
        return ["research"]

    def _review_reasons(
        self,
        asset: dict,
        normalized_title: str,
        document_family: str,
        clean_text: str,
        document_date: str | None,
        effective_date: str | None,
    ) -> list[str]:
        reasons: list[str] = []
        if asset["asset_type"] in {"pdf", "html"} and not asset["local_path"]:
            reasons.append("missing_local_path")
        if not normalized_title or normalized_title.isdigit():
            reasons.append("weak_title")
        if len(normalized_title) < 6:
            reasons.append("short_title")
        if HINDI_TEXT_PATTERN.search(normalized_title):
            reasons.append("title_contains_hindi")
        if document_family in {"scheme_document", "circular", "annual_report"} and not document_date:
            reasons.append("missing_document_date")
        if document_family == "circular" and not effective_date:
            reasons.append("missing_effective_date")
        if not clean_text and asset["asset_type"] in {"pdf", "html"}:
            reasons.append("missing_parsed_text")
        if document_family == "other":
            reasons.append("unclassified_document")
        return reasons

    def _strip_hindi_noise(self, text: str) -> str:
        if not text:
            return ""
        if HINDI_TEXT_PATTERN.search(text):
            text = re.sub(r"[\u0900-\u097F]+", " ", text)
        mojibake = (
            "à¤",
            "à¥",
            "â‚",
            "Ã",
        )
        for token in mojibake:
            if token in text:
                text = text.split(token)[0]
        return re.sub(r"\s+", " ", text).strip(" |-:")

    def _strip_numeric_prefix(self, text: str) -> str:
        cleaned = re.sub(r"^\d+[_\-\s]*", "", text).strip()
        return cleaned or text

    def _is_mojibake_heavy(self, text: str) -> bool:
        markers = len(MOJIBAKE_PATTERN.findall(text))
        return markers >= 2 and markers > max(1, len(text) // 25)

    def _best_context_label(self, hierarchy: list[str]) -> str | None:
        for item in reversed(hierarchy[:-1] if len(hierarchy) > 1 else hierarchy):
            cleaned = self._strip_hindi_noise(item).strip()
            if cleaned and cleaned.lower() not in {
                "credit guarantee schemes",
                "home",
                "about us",
            }:
                return cleaned
        return None

    def _count_by(self, records: Iterable[DocumentRecord], field_name: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        for record in records:
            value = getattr(record, field_name)
            counts[str(value)] = counts.get(str(value), 0) + 1
        return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))

    def _write_jsonl(self, path: Path, rows: Iterable[dict]) -> None:
        with open(path, "w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
