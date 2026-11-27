"""Embed chunks and search them by meaning."""

import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"    
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "



def embed_chunks(chunks, model=None):
    """Turn each chunk's text into a vector."""
    if model is None:
        model = SentenceTransformer(MODEL_NAME)
    texts = [
        f"Policy: {c['policy'].replace('-', ' ')}. "
        f"Insurer: {c['insurer'].replace('-', ' ')}. "
        f"{c['text']}"
        for c in chunks
        
    ]
    vectors = model.encode(texts, show_progress_bar=True)
    return vectors, model


def cosine_similarity(a, b):
    """How similar are two vectors? 1 = identical, 0 = unrelated."""
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def search(query, chunks, vectors, model, k=3):
    """Find the k chunks most similar in meaning to the query."""
    qvec = model.encode(QUERY_PREFIX + query)
    scores = [cosine_similarity(qvec, v) for v in vectors]
    order = np.argsort(scores)[::-1][:k]
    return [(chunks[i], scores[i]) for i in order]


if __name__ == "__main__":
    import json

    import numpy as np

    from claimwise.chunks import chunks_document
    from claimwise.ingest import extract_all

    with open("golden/golden_set.json") as f:
        golden = json.load(f)
    needed = {q["policy"] for q in golden if q["policy"]}
    print(f"Golden set needs {len(needed)} documents")

    docs = extract_all()
    found = {d["policy"] for d in docs}
    missing = needed - found
    if missing:
        print(f"WARNING: {len(missing)} missing from corpus:")
        for m in sorted(missing):
            print(f"  MISSING {m}")
        print()

    docs = [d for d in docs if d["policy"] in needed]
    print(f"Indexing {len(docs)} documents")

    chunks = []
    for d in docs:
        chunks.extend(chunks_document(d))
    print(f"Chunks: {len(chunks)}")

    vectors, model = embed_chunks(chunks)
    print(f"Vectors shape: {vectors.shape}")

    with open("data/processed/chunks.json", "w") as f:
        json.dump(chunks, f)
    np.save("data/processed/vectors.npy", vectors)
    print("Saved chunks.json and vectors.npy")
