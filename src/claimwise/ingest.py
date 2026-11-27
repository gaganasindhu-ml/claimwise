"""Extract clean text from policy PDFs."""

from pathlib import Path

import pymupdf


def clean_page(text):
    """Remove running header/footer lines from one page of text."""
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
        kept.append(s)
    return "\n".join(kept)


def extract_pages(pdf_path):
    """Return a list of cleaned page texts from one PDF."""
    doc = pymupdf.open(pdf_path)
    pages = []
    for page in doc:
        cleaned = clean_page(page.get_text())
        if cleaned.strip():
            pages.append(cleaned)
    return pages


def extract_document(pdf_path):
    """Return one dict describing a document and its pages."""
    path = Path(pdf_path)
    return {
        "insurer": path.parent.name,
        "policy": path.stem,
        "path": str(path),
        "pages": extract_pages(pdf_path),
    }


def extract_all(pattern="data/raw/policies/*/*.pdf", limit=None):
    """Return a list of document dicts, one per PDF."""
    paths = sorted(Path(".").glob(pattern))
    if limit:
        paths = paths[:limit]
    return [extract_document(p) for p in paths]


if __name__ == "__main__":
    docs = extract_all()

    print(f"Documents: {len(docs)}\n")
    for d in docs:
        total_chars = sum(len(p) for p in d["pages"])
        print(f"{d['insurer']} / {d['policy']}")
        print(f"  pages with text: {len(d['pages'])}")
        print(f"  total chars:     {total_chars}")
        print()
