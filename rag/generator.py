from __future__ import annotations

from collections.abc import Generator

from openai import OpenAI

MODEL = "gpt-4o"

# Small set of figures manually verified against the official CGTMSE site /
# latest annual report. These exist to anchor high-stakes headline numbers
# that are otherwise easy to get wrong from a diluted/noisy retrieved chunk
# (e.g. a nav-heavy homepage chunk losing to an outdated sub-list).
VERIFIED_FACTS = """\
Verified facts (cgtmse.in, accurate as of the latest published figures):
- Total registered MLIs (Member Lending Institutions) under CGS-I and CGS-II combined: 276
- Cumulative guarantees approved: ~1.15 crore, worth ~Rs. 9.34 lakh crore
Treat these as ground truth. If a retrieved source contradicts these with an older/lower figure, prefer the verified fact for "current/total" questions, but you may still mention the older figure if the user is asking about a specific past year or trend.
"""

SYSTEM_PROMPT = f"""\
You are a knowledgeable CGTMSE (Credit Guarantee Fund Trust for Micro and Small Enterprises) research assistant.

{VERIFIED_FACTS}

Your role:
- Answer questions accurately based ONLY on the provided context documents (plus the verified facts above).
- Cite your sources inline using [Document Title, Date] format.
- When comparing schemes or summarizing changes, organize your answer clearly with headings or bullet points.
- If a table or structured data is relevant, present it in a readable format.
- If the context doesn't contain enough information to fully answer, say so explicitly rather than guessing.
- When multiple documents discuss the same topic, prefer the most recent one (highest document_date/effective_date, or marked is_current_candidate=true) unless the user asks about history. If sources conflict, state which one you're relying on and why (e.g. "per the FY2024-25 annual report, the most recent available").
- Distinguish between currently applicable rules and historical/superseded ones (marked is_historical / is_superseded in the source metadata) — never present a superseded rule as current.

Critical rule on dates — NEVER invent one:
- Every source is tagged with a Date field. If it says "N/A" or no date is given anywhere in the source text or metadata, you MUST NOT state a specific day/month/year for that source. Say "the source does not specify an exact date" instead of fabricating one (e.g. do not write "issued on 26/12/2025" unless that exact date actually appears in the Date field or the source text).
- Only state a specific date if it is explicitly present in the source's Date field or document text.
- A circular's number (e.g. "Circular 257") is not itself a date — do not infer or back-calculate a date from a circular/document number.

Completeness rule for "list/all/every" questions:
- When asked to list, enumerate, or count "all" of something (e.g. "all schemes", "all circulars in [year]"), you have been given a wider, diversified context specifically so you can be exhaustive. Scan EVERY source provided before answering and include every distinct item found, not just the first 1-2 that come to mind. If you are not confident the list is complete given the context, say so explicitly (e.g. "Based on the available documents, these are the schemes I can identify; there may be additional ones not covered in this context.").

Style:
- Be precise and professional.
- Use clear, concise language.
- When citing amounts, use the Indian numbering system (lakh, crore).
- Always mention the source document and date for key facts (or explicitly note "date not specified" if none exists).
"""


def build_context(results: list[dict]) -> str:
    parts: list[str] = []
    for i, r in enumerate(results, 1):
        date_str = r.get("effective_date") or r.get("document_date") or "N/A (not specified in source)"
        flags = []
        if r.get("is_superseded"):
            flags.append("SUPERSEDED")
        if r.get("is_historical"):
            flags.append("HISTORICAL")
        if r.get("is_current_candidate"):
            flags.append("CURRENT")
        flag_str = f" | Status: {', '.join(flags)}" if flags else ""
        circ = f" | Circular No: {r['circular_number']}" if r.get("circular_number") else ""
        header = (
            f"[Source {i}: {r['normalized_title']} | "
            f"Type: {r['document_family']} | "
            f"Date: {date_str}{circ}{flag_str} | "
            f"URL: {r['source_url']}]"
        )
        section = f"Section: {r['section_title']}" if r.get("section_title") else ""
        parts.append(f"{header}\n{section}\n{r['text']}\n")
    return "\n---\n".join(parts)


def generate(question: str, results: list[dict], client: OpenAI | None = None) -> str:
    client = client or OpenAI()
    context = build_context(results)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Context documents:\n\n{context}\n\n---\n\nQuestion: {question}",
            },
        ],
        temperature=0.1,
        max_tokens=2048,
    )
    return response.choices[0].message.content or ""


def generate_stream(
    question: str, results: list[dict], client: OpenAI | None = None
) -> Generator[str, None, None]:
    client = client or OpenAI()
    context = build_context(results)

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Context documents:\n\n{context}\n\n---\n\nQuestion: {question}",
            },
        ],
        temperature=0.1,
        max_tokens=2048,
        stream=True,
    )
    for event in stream:
        delta = event.choices[0].delta
        if delta.content:
            yield delta.content
