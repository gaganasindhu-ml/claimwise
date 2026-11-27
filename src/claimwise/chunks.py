"""Split documents into chunks with metadata."""

import re

SECTION_RE = re.compile(r"^\d+\.\s+\S")


def chunk_text(text, max_chars=1200):
    """Split text into chunks of whole paragraphs, each under max_chars."""
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks = []
    current = ""
    for p in paragraphs:
        if len(current) + len(p) + 1 <= max_chars:
            current = (current + "\n" + p).strip()
        else:
            if current:
                chunks.append(current)
            current = p
    if current:
        chunks.append(current)
    return chunks


def split_sections(page_text):
    """Split a page into (heading, body) sections at numbered headings."""
    lines = [l.strip() for l in page_text.split("\n") if l.strip()]
    sections = []
    heading = ""
    body = []

    for line in lines:
        if SECTION_RE.match(line) and len(line) < 120:
            if heading or body:
                sections.append((heading, "\n".join(body)))
            heading = line
            body = []
        else:
            body.append(line)

    if heading or body:
        sections.append((heading, "\n".join(body)))
    return sections


def chunks_document(doc, max_chars=1200):
    """Turn one document into chunk dicts, keeping section metadata."""
    chunks = []
    for page_num, page_text in enumerate(doc["pages"], start=1):
        for heading, body in split_sections(page_text):
            text = f"{heading}\n{body}".strip() if heading else body.strip()
            if not text:
                continue
            for piece in chunk_text(text, max_chars):
                chunks.append({
                    "text": piece,
                    "insurer": doc["insurer"],
                    "policy": doc["policy"],
                    "page": page_num,
                    "section": heading,
                })
    return chunks


if __name__ == "__main__":
    from claimwise.ingest import extract_all
    
    docs = extract_all()
    all_chunks = []
    for d in docs:
        all_chunks.extend(chunks_document(d))
        
    print(f"Documents: {len(docs)}")
    print(f"Total chunks: {len(all_chunks)}")
    print(f"Avg Chars/chunk: {sum(len(c['text']) for c in all_chunks) // len(all_chunks)}")
    print()
    print("=== EXAMPLE CHUNK ===")
    c = all_chunks[0]
    print(f"insurer: {c['insurer']}")
    print(f"policy:  {c['policy']}")
    print(f"page:    {c['page']}")
    print(f"text:\n{c['text'][:500]}")