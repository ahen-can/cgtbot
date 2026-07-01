from __future__ import annotations

import json
import pickle
import re
import sys
from pathlib import Path

import faiss
import numpy as np
from openai import OpenAI

CHUNKS_PATH = Path("artifacts/chunks.jsonl")
INDEX_PATH = Path("artifacts/faiss.index")
STORE_PATH = Path("artifacts/chunk_store.pkl")

MODEL = "text-embedding-3-large"
DIMENSIONS = 3072
BATCH_SIZE = 128
MIN_CHUNK_CHARS = 80

HINDI_RE = re.compile(r"[ऀ-ॿ]")


def _is_hindi_dominant(text: str) -> bool:
    hindi_chars = len(HINDI_RE.findall(text))
    return len(text) > 0 and hindi_chars / len(text) > 0.2


def load_chunks() -> list[dict]:
    chunks = []
    with open(CHUNKS_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            chunk = json.loads(line)
            if chunk["char_count"] < MIN_CHUNK_CHARS:
                continue
            if _is_hindi_dominant(chunk["text"]):
                continue
            chunks.append(chunk)
    return chunks


def embed_batch(client: OpenAI, texts: list[str]) -> list[list[float]]:
    response = client.embeddings.create(model=MODEL, input=texts)
    return [item.embedding for item in response.data]


def build_index(rebuild: bool = False) -> None:
    if INDEX_PATH.exists() and STORE_PATH.exists() and not rebuild:
        with open(STORE_PATH, "rb") as f:
            existing = pickle.load(f)
        print(f"Index already exists with {len(existing)} chunks. Use --rebuild to recreate.")
        return

    client = OpenAI()
    chunks = load_chunks()
    print(f"Loaded {len(chunks)} chunks (filtered out chunks < {MIN_CHUNK_CHARS} chars)")

    texts = [c["text"] for c in chunks]
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        print(f"  Embedding batch {i // BATCH_SIZE + 1}/{(len(texts) - 1) // BATCH_SIZE + 1} ({len(batch)} chunks)...")
        embeddings = embed_batch(client, batch)
        all_embeddings.extend(embeddings)

    matrix = np.array(all_embeddings, dtype=np.float32)
    faiss.normalize_L2(matrix)

    index = faiss.IndexFlatIP(DIMENSIONS)
    index.add(matrix)

    faiss.write_index(index, str(INDEX_PATH))
    with open(STORE_PATH, "wb") as f:
        pickle.dump(chunks, f)

    print(f"Built FAISS index: {index.ntotal} vectors ({DIMENSIONS}d)")
    print(f"Saved: {INDEX_PATH}, {STORE_PATH}")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    rebuild = "--rebuild" in sys.argv
    build_index(rebuild=rebuild)
