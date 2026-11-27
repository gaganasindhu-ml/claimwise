"""Compare golden-set documents against the corpus."""

import glob
import json

with open("golden/golden_set.json") as f:
    golden = json.load(f)

needed = sorted({q["policy"] for q in golden if q["policy"]})
print(f"Golden set needs {len(needed)} documents\n")

for p in needed:
    hits = glob.glob(f"data/raw/policies/*/{p}.pdf")
    print(f"{'OK     ' if hits else 'MISSING'} {p}")

print()
all_files = sorted(glob.glob("data/raw/policies/*/*.pdf"))
print(f"Corpus has {len(all_files)} documents")
print(f"Not used by the golden set: {len(all_files) - len(needed)}")
