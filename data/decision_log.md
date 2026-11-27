### D1 — Policy name in the embedded text
Problem: 8 insurers write near-identical clauses; text-only embeddings
couldn't tell them apart.
Fix: prepend "Policy: X. Insurer: Y." to each chunk before embedding.
Result: 2.9% → 11.4% top-1.


### D7 — Embedding model
| | |
|---|---|
| Options | all-MiniLM-L6-v2 (256 tokens) / bge-small-en-v1.5 (512 tokens) |
| Chose | whichever scored higher on the 35-question set |
| Why | MiniLM truncates chunks over 256 tokens; bge handles 512 |
| Result | MiniLM 48.6% → bge X% top-1 |
