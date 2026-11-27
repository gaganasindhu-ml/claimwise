"""Evaluate retrieval — two metrics, with policy-aware filtering."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import numpy as np
from sentence_transformers import SentenceTransformer

from claimwise.index import MODEL_NAME, search

STOP = {
    "hospitalisation", "reimbursement", "treatment", "expenses",
    "policy", "insured", "company", "medical", "coverage",
    "hospital", "patient", "amount", "payable", "claim",
}


def normalize(t):
    return str(t).lower().replace(",", "")


def tokens(answer):
    text = normalize(answer)
    nums = [n for n in re.findall(r"\d+", text) if len(n) >= 3]
    words = [w for w in re.findall(r"[a-z]{7,}", text) if w not in STOP]
    return nums + words[:8]


def contains_answer(text, gold):
    toks = tokens(gold)
    if not toks:
        return False
    t = normalize(text)
    hits = sum(1 for k in toks if k in t)
    return hits / len(toks) >= 0.6


ALIASES = {
    "icihlip23144v072223-icici-lombard-complete-health-insurance": "complete health 2023",
    "icici-complete-health-2013": "complete health 2013",
}


def word_tokens(text):
    """Lowercase, hyphens to spaces, keep only letters and digits."""
    return set(re.findall(r"[a-z0-9]+", text.lower().replace("-", " ")))


def detect_policy(question, policies):
    q_tokens = word_tokens(question)
    best, best_score = None, 0.0
    for p in policies:
        name = ALIASES.get(p, p)
        p_tokens = word_tokens(name)
        if not p_tokens:
            continue
        score = len(q_tokens & p_tokens) / len(p_tokens)
        if score > best_score:
            best, best_score = p, score
    return best if best_score >= 0.5 else None


with open("data/processed/chunks.json") as f:
    chunks = json.load(f)
vectors = np.load("data/processed/vectors.npy")
model = SentenceTransformer(MODEL_NAME)

with open("golden/golden_set.json") as f:
    golden = json.load(f)

by_policy = {}
for i, c in enumerate(chunks):
    by_policy.setdefault(c["policy"], []).append(i)

single = [
    q for q in golden
    if q["answerable"]
    and q["page"] is not None
    and q["type"].strip().lower() != "cross-policy"
]

p1 = p3 = c1 = c3 = 0
filtered_count = 0
content_fails = []

for q in single:
    named = detect_policy(q["question"], by_policy.keys())
    if named:
        idx = by_policy[named]
        sub_chunks = [chunks[i] for i in idx]
        sub_vectors = vectors[idx]
        results = search(q["question"], sub_chunks, sub_vectors, model, k=3)
        filtered_count += 1
    else:
        results = search(q["question"], chunks, vectors, model, k=3)

    got = [(c["policy"], c["page"]) for c, _ in results]
    expected = (q["policy"], q["page"])

    p1 += got[0] == expected
    p3 += expected in got

    h1c = contains_answer(results[0][0]["text"], q["gold_answer"])
    h3c = any(contains_answer(c["text"], q["gold_answer"]) for c, _ in results)
    c1 += h1c
    c3 += h3c

    if not h3c:
        content_fails.append((q["qid"], q["question"], q["gold_answer"][:80], named))

n = len(single)
print(f"Questions evaluated: {n}")
print(f"Policy-filtered    : {filtered_count}/{n}\n")
print(f"{'':22}{'Top-1':>10}{'Top-3':>10}")
print(f"{'Exact page match':22}{p1:>7}/{n}{p3:>8}/{n}")
print(f"{'Answer found':22}{c1:>7}/{n}{c3:>8}/{n}")
print()
print(f"Top-1 exact page : {p1 / n:.1%}   |  Top-3 exact page : {p3 / n:.1%}")
print(f"Top-1 answer     : {c1 / n:.1%}   |  Top-3 answer     : {c3 / n:.1%}")

if content_fails:
    print(f"\nTrue retrieval failures ({len(content_fails)}):")
    for qid, question, gold, named in content_fails:
        tag = f"[filtered: {named}]" if named else "[no filter]"
        print(f"\n  {qid}: {question[:65]} {tag}")
        print(f"    expected: {gold}")
