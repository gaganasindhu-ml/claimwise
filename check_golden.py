"""Verify golden set page numbers against the actual PDFs."""

import glob
import re

import pandas as pd
import pymupdf

df = pd.read_csv("golden/claims-rag-golden-set-50.csv")

# Words that appear on almost every page - useless as fingerprints
STOP = {
    "hospitalisation", "reimbursement", "treatment", "expenses",
    "policy", "insured", "company", "medical", "coverage",
    "hospital", "patient", "amount", "payable", "claim",
}


def normalize(text):
    """Lowercase and remove commas so '20,000' matches '20000'."""
    return str(text).lower().replace(",", "")


def tokens(answer):
    """Distinctive bits: numbers (3+ digits) and non-generic long words."""
    text = normalize(answer)
    nums = [n for n in re.findall(r"\d+", text) if len(n) >= 3]
    words = [w for w in re.findall(r"[a-z]{7,}", text) if w not in STOP]
    return nums + words[:8]


ok = moved = weak = skipped = 0

for _, row in df.iterrows():
    if pd.isna(row["page"]):
        skipped += 1
        continue
    if str(row["type"]).lower() == "cross-policy":
        skipped += 1
        continue

    files = glob.glob(f"data/raw/policies/*/{row['file']}")
    if not files:
        print(f"{row['qid']}: FILE NOT FOUND  {row['file']}")
        weak += 1
        continue

    doc = pymupdf.open(files[0])
    toks = tokens(row["gold_answer"])
    if not toks:
        print(f"{row['qid']}: NO TOKENS")
        weak += 1
        continue

    stated = int(row["page"])
    best_page, best_ratio = None, 0.0

    for offset in (0, -1, 1, -2, 2):        # stated page FIRST, so it wins ties
        p = stated + offset
        if 1 <= p <= len(doc):
            text = normalize(doc[p - 1].get_text())
            hits = sum(1 for t in toks if t in text)
            ratio = hits / len(toks)
            if ratio > best_ratio:
                best_page, best_ratio = p, ratio

    if best_page == stated and best_ratio >= 0.5:
        ok += 1
        print(f"{row['qid']}: OK       page {stated}  ({best_ratio:.0%})")
    elif best_ratio >= 0.5:
        moved += 1
        print(f"{row['qid']}: MOVE     {stated} -> {best_page}  ({best_ratio:.0%})")
    else:
        weak += 1
        print(f"{row['qid']}: WEAK     best {best_page} at {best_ratio:.0%}")

print()
print(f"OK: {ok}   MOVE: {moved}   WEAK: {weak}   SKIPPED: {skipped}")
