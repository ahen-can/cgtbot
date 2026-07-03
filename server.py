from __future__ import annotations

import asyncio
import json

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import AsyncOpenAI
from sse_starlette.sse import EventSourceResponse

from rag.generator import build_context, SYSTEM_PROMPT, MODEL
from rag.retriever import Retriever

load_dotenv()

app = FastAPI(title="CGTMSE Knowledge Assistant")

_retriever: Retriever | None = None
_aclient: AsyncOpenAI | None = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever


def get_aclient() -> AsyncOpenAI:
    global _aclient
    if _aclient is None:
        _aclient = AsyncOpenAI()
    return _aclient


@app.get("/")
def landing() -> FileResponse:
    return FileResponse("static/landing.html")


@app.get("/internal")
def persona_internal() -> FileResponse:
    return FileResponse("static/internal.html")


@app.get("/mli")
def persona_mli() -> FileResponse:
    return FileResponse("static/mli.html")


@app.get("/sales")
def persona_sales() -> FileResponse:
    return FileResponse("static/sales.html")


@app.get("/customer")
def persona_customer() -> FileResponse:
    return FileResponse("static/customer.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/chat")
async def chat(q: str = "") -> EventSourceResponse:
    question = q.strip()

    async def event_stream():
        if not question:
            yield {"event": "error", "data": "Empty question."}
            return

        retriever = get_retriever()
        # Retriever.query is blocking (FAISS + BM25) — run in a thread
        results = await asyncio.to_thread(retriever.query, question)
        context = build_context(results)

        sources = [
            {
                "title": r["normalized_title"],
                "family": r["document_family"],
                "date": r.get("effective_date") or r.get("document_date"),
                "url": r.get("source_url"),
            }
            for r in results
            if r.get("score", 0) > 0
        ]
        seen_titles: set[str] = set()
        unique_sources = []
        for s in sources:
            if s["title"] in seen_titles:
                continue
            seen_titles.add(s["title"])
            unique_sources.append(s)
        unique_sources = unique_sources[:8]

        yield {"event": "sources", "data": json.dumps(unique_sources)}

        aclient = get_aclient()
        stream = await aclient.chat.completions.create(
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
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield {"event": "token", "data": delta.content}

        yield {"event": "done", "data": ""}

    return EventSourceResponse(event_stream())


app.mount("/static", StaticFiles(directory="static"), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
