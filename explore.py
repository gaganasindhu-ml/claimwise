import pymupdf
import glob

files = sorted(glob.glob("data/raw/policies/*/*.pdf"))
doc = pymupdf.open(files[0])

print("File:", files[0])
print("Pages:", len(doc))
print()

for i in range(len(doc)):
    text = doc[i].get_text()
    print(f"--- PAGE {i + 1} | {len(text)} chars ---")
    print(text[:200])
    print() 
    
page = doc[6]
print("DEFAULT:", page.get_text()[:400])
print("SORTED:", page.get_text(sort=True)[:400])
for b in page.get_text("blocks")[:4]:
    print("BLOCK:", repr(b[4][:150]))


import pymupdf
import glob

files = sorted(glob.glob("data/raw/policies/*/*.pdf"))
doc = pymupdf.open(files[0])

print("File:", files[0])
print("Pages:", len(doc))
print()


def clean_page(text):
    lines = [l for l in text.split("\n") if l.strip()]
    kept = []
    for i, s in enumerate(lines):
        if s == "Extra Care Plus":
            continue
        if "CIN:" in s and "UIN:" in s:
            continue
        if s == "Bajaj Allianz General Insurance Company Limited":
            continue
        if i < 3 and s.isdigit():
            continue
        kept.append(s)                # ← the missing line
    return "\n".join(kept)


print("=== PAGE 7 (prose) ===")
print(clean_page(doc[6].get_text())[:600])

print("\n=== PAGE 27 (list) ===")
print(clean_page(doc[26].get_text())[:600])
