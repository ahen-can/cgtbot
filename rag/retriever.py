from __future__ import annotations

import json
import pickle
import re
import sys
from pathlib import Path

import faiss
import numpy as np
from openai import OpenAI
from rank_bm25 import BM25Okapi

INDEX_PATH = Path("artifacts/faiss.index")
STORE_PATH = Path("artifacts/chunk_store.pkl")

EMBED_MODEL = "text-embedding-3-large"
VECTOR_K = 40
BM25_K = 40
FINAL_K = 11
BROAD_K = 16
RRF_K = 60

RECENCY_KEYWORDS = re.compile(
    r"\b(latest|current|currently|applicable|present|existing|updated|new|recent)\b",
    re.IGNORECASE,
)
HISTORY_KEYWORDS = re.compile(
    r"\b(history|historical|over the years|trend|growth|since|evolution)\b",
    re.IGNORECASE,
)
BROAD_QUERY_KEYWORDS = re.compile(
    r"\b(all|list|every|each|enumerate|complete list|full list|summary of|"
    r"how many (schemes|circulars|mlis|nbfcs)|\d+\s+(latest|recent|newest))\b",
    re.IGNORECASE,
)
# Acronym/synonym expansion so short domain terms hit the right family/keyword
# matches even when the query doesn't spell out the full phrase.
ACRONYM_EXPANSIONS: dict[str, list[str]] = {
    "mli": ["member lending institution"],
    "mlis": ["member lending institutions"],
    "nbfc": ["non-banking financial company", "list of mli"],
    "nbfcs": ["non-banking financial companies", "list of mli"],
    "agf": ["annual guarantee fee"],
    "cgs1": ["cgs-i"],
    "cgs2": ["cgs-ii"],
    "rfp": ["tender", "request for proposal"],
    "rfe": ["tender", "request for empanelment"],
}
# Each family maps to a list of keyword GROUPS; a group matches if ANY of its
# words/phrases appears in the query (word-level OR), avoiding the old bug
# where a full multi-word phrase like "nbfc list" had to appear verbatim.
TIME_COMPETITIVE_FAMILIES = {"circular", "annual_report", "tender_or_rfp", "policy"}
FAMILY_HINTS: dict[str, list[str]] = {
    "circular": ["circular", "notification", "amendment"],
    "scheme_document": ["scheme", "cgs-i", "cgs-ii", "cgscl", "cgssd", "svanidhi", "vishwakarma", "treds"],
    "faq": ["faq", "frequently asked", "question"],
    "annual_report": ["annual report", "performance", "financials", "growth", "trend"],
    "mli_list": ["mli", "mlis", "nbfc", "nbfcs", "member lending", "bank list", "registered"],
    "guideline": ["guideline", "fee structure", "fee"],
    "tender_or_rfp": ["rfp", "tender", "bid", "proposal", "empanelment", "rfe", "consultant", "procurement"],
}


class Retriever:
    def __init__(self) -> None:
        self.index = faiss.read_index(str(INDEX_PATH))
        with open(STORE_PATH, "rb") as f:
            self.chunks: list[dict] = pickle.load(f)
        self.client = OpenAI()

        tokens_list = [self._tokenize(c["text"]) for c in self.chunks]
        self.bm25 = BM25Okapi(tokens_list)

        self._doc_lookup: dict[str, dict] = {}
        docs_path = Path("artifacts/documents.jsonl")
        if docs_path.exists():
            with open(docs_path, "r", encoding="utf-8") as f:
                for line in f:
                    doc = json.loads(line.strip())
                    self._doc_lookup[doc["doc_id"]] = doc

        self._doc_chunk_indices: dict[str, list[int]] = {}
        for i, c in enumerate(self.chunks):
            self._doc_chunk_indices.setdefault(c["doc_id"], []).append(i)

    # Families made of many tiny, context-free fragments (e.g. one company
    # name per chunk) where a single matching chunk is a strong signal the
    # whole document - a roster/list - is what the user actually needs.
    EXPAND_FULL_DOC_FAMILIES = {"mli_list"}

    def query(self, text: str, top_k: int | None = None) -> list[dict]:
        is_broad = bool(BROAD_QUERY_KEYWORDS.search(text))
        if top_k is None:
            top_k = BROAD_K if is_broad else FINAL_K

        expanded_text = self._expand_acronyms(text)
        vector_results = self._vector_search(expanded_text)
        bm25_results = self._bm25_search(expanded_text)
        fused = self._rrf_fuse(vector_results, bm25_results)
        reranked = self._metadata_rerank(fused, text)

        original_count = len(reranked[:top_k])
        reranked = self._expand_list_documents(reranked, top_k)
        # The expanded sibling chunks were appended after the original top_k
        # window, so widen the slice to cover them too (they carry score=0.0
        # and are sorted after every real-scored chunk already).
        effective_top_k = top_k + (len(reranked) - len(fused)) if len(reranked) > len(fused) else top_k
        effective_top_k = max(effective_top_k, original_count)

        if is_broad:
            return self._diversify(reranked, effective_top_k)
        return reranked[:effective_top_k]

    def _expand_list_documents(self, results: list[dict], top_k: int) -> list[dict]:
        """If a high-ranked chunk belongs to an EXPAND_FULL_DOC_FAMILIES doc,
        splice in the rest of that doc's chunks (in original order) right
        after it, since each chunk alone (e.g. one company name) carries too
        little context to rank well individually."""
        # Look deeper than top_k: RRF fusion with BM25 systematically buries
        # these single-fact-per-chunk families (e.g. one company name, no
        # token overlap with a phrased question) even when vector search
        # alone ranks them #1, so a generous window is needed to catch them.
        expand_doc_ids = [
            r["doc_id"]
            for r in results[:25]
            if r["document_family"] in self.EXPAND_FULL_DOC_FAMILIES
        ]
        if not expand_doc_ids:
            return results

        seen_chunk_ids = {r["chunk_id"] for r in results}
        out = list(results)
        for doc_id in dict.fromkeys(expand_doc_ids):
            for idx in self._doc_chunk_indices.get(doc_id, []):
                chunk = self.chunks[idx]
                if chunk["chunk_id"] in seen_chunk_ids:
                    continue
                doc = self._doc_lookup.get(doc_id, {})
                out.append({
                    "chunk_id": chunk["chunk_id"],
                    "doc_id": doc_id,
                    "text": chunk["text"],
                    "score": 0.0,
                    "normalized_title": chunk.get("normalized_title", ""),
                    "document_family": chunk.get("document_family", ""),
                    "document_date": chunk.get("document_date"),
                    "effective_date": chunk.get("effective_date"),
                    "source_url": chunk.get("source_url", ""),
                    "section_title": chunk.get("section_title"),
                    "chunk_type": chunk.get("chunk_type", ""),
                    "contains_table": chunk.get("contains_table", False),
                    "priority_band": chunk.get("priority_band", ""),
                    "circular_number": doc.get("circular_number"),
                    "is_historical": doc.get("is_historical", False),
                    "is_superseded": doc.get("is_superseded", False),
                    "is_current_candidate": doc.get("is_current_candidate", False),
                })
                seen_chunk_ids.add(chunk["chunk_id"])
        return out

    @staticmethod
    def _expand_acronyms(text: str) -> str:
        tokens = re.findall(r"\w+", text.lower())
        extras = []
        for tok in tokens:
            extras.extend(ACRONYM_EXPANSIONS.get(tok, []))
        return text if not extras else f"{text} {' '.join(extras)}"

    @staticmethod
    def _diversify(results: list[dict], top_k: int, per_doc_cap: int = 2) -> list[dict]:
        """For 'list all X' queries, cap chunks-per-document so the result set
        spans many documents/families instead of being dominated by whichever
        single doc scored highest."""
        out: list[dict] = []
        doc_counts: dict[str, int] = {}
        leftover: list[dict] = []
        for r in results:
            doc_id = r["doc_id"]
            if doc_counts.get(doc_id, 0) < per_doc_cap:
                out.append(r)
                doc_counts[doc_id] = doc_counts.get(doc_id, 0) + 1
            else:
                leftover.append(r)
            if len(out) >= top_k:
                break
        if len(out) < top_k:
            out.extend(leftover[: top_k - len(out)])
        return out[:top_k]

    def _vector_search(self, text: str) -> list[tuple[int, float]]:
        response = self.client.embeddings.create(model=EMBED_MODEL, input=[text])
        query_vec = np.array([response.data[0].embedding], dtype=np.float32)
        faiss.normalize_L2(query_vec)
        scores, indices = self.index.search(query_vec, VECTOR_K)
        return [(int(idx), float(score)) for idx, score in zip(indices[0], scores[0]) if idx >= 0]

    def _bm25_search(self, text: str) -> list[tuple[int, float]]:
        tokens = self._tokenize(text)
        scores = self.bm25.get_scores(tokens)
        top_indices = np.argsort(scores)[::-1][:BM25_K]
        return [(int(idx), float(scores[idx])) for idx in top_indices if scores[idx] > 0]

    def _rrf_fuse(
        self,
        vector_results: list[tuple[int, float]],
        bm25_results: list[tuple[int, float]],
    ) -> list[tuple[int, float]]:
        scores: dict[int, float] = {}
        for rank, (idx, _) in enumerate(vector_results):
            scores[idx] = scores.get(idx, 0) + 1.0 / (RRF_K + rank + 1)
        for rank, (idx, _) in enumerate(bm25_results):
            scores[idx] = scores.get(idx, 0) + 1.0 / (RRF_K + rank + 1)
        return sorted(scores.items(), key=lambda x: -x[1])

    def _metadata_rerank(self, fused: list[tuple[int, float]], query: str) -> list[dict]:
        wants_recent = bool(RECENCY_KEYWORDS.search(query))
        wants_history = bool(HISTORY_KEYWORDS.search(query))
        query_lower = query.lower()

        matched_families: set[str] = set()
        for family, keywords in FAMILY_HINTS.items():
            if any(kw in query_lower for kw in keywords):
                matched_families.add(family)

        results: list[dict] = []
        seen_docs: dict[str, int] = {}

        for idx, rrf_score in fused:
            chunk = self.chunks[idx]
            doc = self._doc_lookup.get(chunk["doc_id"], {})
            score = rrf_score * chunk.get("retrieval_weight", 1.0)

            if chunk.get("document_family") in matched_families:
                score *= 1.3
            elif len(matched_families) == 1:
                # A single, confident family signal (e.g. query says "RFP" /
                # "circular" / "MLI list") means off-family hits are very
                # likely BM25 noise (the tokenizer has no stopword removal,
                # so generic FAQ/RTI text can score deceptively high). Don't
                # fully exclude them, but demote them hard.
                score *= 0.25

            # is_current_candidate is hardcoded True for entire evergreen
            # families (faq/guideline/scheme_document/html_page/mli_list) in
            # the metadata builder, so boosting on it would just reward family
            # membership rather than actual recency. Also gate on the query
            # actually being topically about this family (matched_families) -
            # otherwise a dated-but-irrelevant circular can out-rank an
            # undated-but-on-topic document just by having any date at all.
            chunk_family = chunk.get("document_family")
            if (
                wants_recent
                and chunk_family in TIME_COMPETITIVE_FAMILIES
                and (chunk_family in matched_families or not matched_families)
            ):
                if doc.get("is_current_candidate"):
                    score *= 1.4
                if doc.get("is_superseded"):
                    score *= 0.3
                if doc.get("is_historical") and not wants_history:
                    score *= 0.5

            if wants_history and doc.get("is_historical"):
                score *= 1.3

            if doc.get("is_superseded") and not wants_history:
                score *= 0.5

            doc_id = chunk["doc_id"]
            doc_count = seen_docs.get(doc_id, 0)
            if doc_count >= 3:
                score *= 0.4
            seen_docs[doc_id] = doc_count + 1

            results.append({
                "chunk_id": chunk["chunk_id"],
                "doc_id": chunk["doc_id"],
                "text": chunk["text"],
                "score": score,
                "normalized_title": chunk.get("normalized_title", ""),
                "document_family": chunk.get("document_family", ""),
                "document_date": chunk.get("document_date"),
                "effective_date": chunk.get("effective_date"),
                "source_url": chunk.get("source_url", ""),
                "section_title": chunk.get("section_title"),
                "chunk_type": chunk.get("chunk_type", ""),
                "contains_table": chunk.get("contains_table", False),
                "priority_band": chunk.get("priority_band", ""),
                "circular_number": doc.get("circular_number"),
                "is_historical": doc.get("is_historical", False),
                "is_superseded": doc.get("is_superseded", False),
                "is_current_candidate": doc.get("is_current_candidate", False),
            })

        results.sort(key=lambda r: -r["score"])
        return results

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"\w+", text.lower())


if __name__ == "__main__":
    import io

    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    from dotenv import load_dotenv
    load_dotenv()

    question = " ".join(sys.argv[1:]) or "What is the guarantee coverage under CGS-I?"
    retriever = Retriever()
    results = retriever.query(question)

    print(f"\nQuery: {question}\n")
    for i, r in enumerate(results, 1):
        print(f"--- Result {i} (score={r['score']:.4f}) ---")
        print(f"  Title : {r['normalized_title']}")
        print(f"  Family: {r['document_family']} | Date: {r['document_date']} | Type: {r['chunk_type']}")
        print(f"  URL   : {r['source_url']}")
        print(f"  Text  : {r['text'][:200]}...")
        print()
