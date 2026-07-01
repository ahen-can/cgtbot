from __future__ import annotations

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

from rag.generator import build_context, MODEL, SYSTEM_PROMPT
from rag.retriever import Retriever

load_dotenv()

st.set_page_config(
    page_title="CGTMSE Assistant",
    page_icon="🏦",
    layout="wide",
)

st.markdown(
    """
    <style>
    .source-card {
        background-color: #f0f2f6;
        border-left: 3px solid #1f77b4;
        padding: 0.6rem 1rem;
        margin: 0.3rem 0;
        border-radius: 0 4px 4px 0;
        font-size: 0.85rem;
    }
    .source-title { font-weight: 600; color: #1f77b4; }
    .source-meta { color: #666; font-size: 0.8rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("CGTMSE Research Assistant")
st.caption("Ask questions about CGTMSE schemes, circulars, guidelines, and more.")


@st.cache_resource
def get_retriever() -> Retriever:
    return Retriever()


@st.cache_resource
def get_client() -> OpenAI:
    return OpenAI()


if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander(f"📄 Sources ({len(msg['sources'])})"):
                for src in msg["sources"]:
                    date_str = src.get("effective_date") or src.get("document_date") or "N/A"
                    st.markdown(
                        f'<div class="source-card">'
                        f'<span class="source-title">{src["normalized_title"]}</span><br>'
                        f'<span class="source-meta">{src["document_family"]} · {date_str} · '
                        f'<a href="{src["source_url"]}" target="_blank">source</a></span><br>'
                        f'<small>{src["text"][:300]}{"..." if len(src["text"]) > 300 else ""}</small>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )

if question := st.chat_input("Ask about CGTMSE schemes, circulars, fees..."):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    retriever = get_retriever()
    client = get_client()

    with st.chat_message("assistant"):
        with st.spinner("Searching knowledge base..."):
            results = retriever.query(question)

        context = build_context(results)
        stream = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                *[
                    {"role": m["role"], "content": m["content"]}
                    for m in st.session_state.messages[-6:]
                ],
                {
                    "role": "user",
                    "content": f"Context documents:\n\n{context}\n\n---\n\nQuestion: {question}",
                },
            ],
            temperature=0.1,
            max_tokens=2048,
            stream=True,
        )

        answer = st.write_stream(stream)

        with st.expander(f"📄 Sources ({len(results)})"):
            for src in results:
                date_str = src.get("effective_date") or src.get("document_date") or "N/A"
                st.markdown(
                    f'<div class="source-card">'
                    f'<span class="source-title">{src["normalized_title"]}</span><br>'
                    f'<span class="source-meta">{src["document_family"]} · {date_str} · '
                    f'<a href="{src["source_url"]}" target="_blank">source</a></span><br>'
                    f'<small>{src["text"][:300]}{"..." if len(src["text"]) > 300 else ""}</small>'
                    f"</div>",
                    unsafe_allow_html=True,
                )

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
        "sources": results,
    })
