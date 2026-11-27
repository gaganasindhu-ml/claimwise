"""Convert the golden set CSV to JSON for evaluation."""

import json

import pandas as pd

df = pd.read_csv("golden/claims-rag-golden-set-50.csv")

rows = []
for _, r in df.iterrows():
    page = None if pd.isna(r["page"]) else int(r["page"])
    rows.append({
        "qid": r["qid"],
        "type": str(r["type"]).strip(),
        "question": r["question"],
        "policy": None if page is None else str(r["file"]).replace(".pdf", ""),
        "page": page,
        "answerable": str(r["answerable"]).strip().lower() == "yes",
        "gold_answer": str(r["gold_answer"]),

    })

with open("golden/golden_set.json", "w") as f:
    json.dump(rows, f, indent=2)

print(f"Wrote {len(rows)} rows to golden/golden_set.json")
print(f"  answerable with page : {sum(1 for r in rows if r['answerable'] and r['page'])}")
print(f"  cross-policy (no page): {sum(1 for r in rows if r['answerable'] and not r['page'])}")
print(f"  unanswerable         : {sum(1 for r in rows if not r['answerable'])}")
