"""ClaimWise — Streamlit frontend."""

import json
import os
import re
import sys

import numpy as np
import streamlit as st
from sentence_transformers import SentenceTransformer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from claimwise.generate import generate_answer
from claimwise.index import MODEL_NAME, QUERY_PREFIX, cosine_similarity

st.set_page_config(page_title="ClaimWise", page_icon="📄", layout="wide")

ALIASES = {
    "icihlip23144v072223-icici-lombard-complete-health-insurance": "complete health 2023",
    "icici-complete-health-2013": "complete health 2013",
}


def word_tokens(text):
    return set(re.findall(r"[a-z0-9]+", text.lower().replace("-", " ")))


def detect_policy(question, policies):
    q_tokens = word_tokens(question)
    best, best_score = None, 0.0
    for p in policies:
        p_tokens = word_tokens(ALIASES.get(p, p))
        if not p_tokens:
            continue
        score = len(q_tokens & p_tokens) / len(p_tokens)
        if score > best_score:
            best, best_score = p, score
    return best if best_score >= 0.5 else None


def search_chunks(query, chunks, vectors, model, k=3):
    qvec = model.encode(QUERY_PREFIX + query)
    scores = [cosine_similarity(qvec, v) for v in vectors]
    order = np.argsort(scores)[::-1][:k]
    return [(chunks[i], scores[i]) for i in order]


@st.cache_resource
def load_everything():
    with open("data/processed/chunks.json") as f:
        chunks = json.load(f)
    vectors = np.load("data/processed/vectors.npy")
    model = SentenceTransformer(MODEL_NAME)
    by_policy = {}
    for i, c in enumerate(chunks):
        by_policy.setdefault(c["policy"], []).append(i)
    return chunks, vectors, model, by_policy


st.title("📄 ClaimWise")
st.caption(
    "Ask questions about Indian health insurance policies. "
    "Every answer cites the clause it came from, or says it doesn't know."
)

chunks, vectors, model, by_policy = load_everything()

col1, col2 = st.columns([1, 3])
with col1:
    options = ["All policies"] + sorted(by_policy.keys())
    selected = st.selectbox("Search in", options)
with col2:
    question = st.text_input(
        "Your question",
        placeholder="e.g. What is the waiting period for pre-existing diseases?",
    )

if st.button("Ask", type="primary") and question.strip():
    with st.spinner("Searching policies…"):
        named = None if selected == "All policies" else selected
        if named is None:
            named = detect_policy(question, by_policy.keys())

        if named:
            idx = by_policy[named]
            sub_chunks = [chunks[i] for i in idx]
            sub_vectors = vectors[idx]
            results = search_chunks(question, sub_chunks, sub_vectors, model, k=3)
            st.info(f"Searching only: **{named}**")
        else:
            results = search_chunks(question, chunks, vectors, model, k=3)
            st.info("Searching all policies")

        top_chunks = [c for c, _ in results]
        answer = generate_answer(question, top_chunks)

    st.markdown("### Answer")
    st.write(answer)

    if "enough information" in answer.lower():
        st.warning("No relevant clause found in the indexed policies.")
    else:
        with st.expander(f"Sources ({len(results)})"):
            for chunk, score in results:
                section = chunk.get("section") or "—"
                st.markdown(
                    f"**{chunk['policy']}** · page {chunk['page']} · "
                    f"{section} · score `{score:.3f}`"
                )
                st.text(chunk["text"][:500])
                st.divider()
