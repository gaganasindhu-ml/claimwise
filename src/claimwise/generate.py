"""Generate a cited answer from retrieved chunks."""

import os

from groq import Groq

MODEL = "openai/gpt-oss-20b"

SYSTEM_PROMPT = """You are an insurance policy assistant.

Answer the user's question using ONLY the context provided.
If the context does not contain the answer, say exactly:
"I don't have enough information in the provided policies to answer that."

Always cite the source after each claim using the format [<policy-name>, page N].
Replace <policy-name> with the exact policy name from the context label.
Never write the literal word "policy".
Example: [niva-health-premia, page 41]

Never use knowledge from outside the context."""


def build_context(chunks):
    """Format the retrieved chunks into a labelled context block."""
    parts = []
    for c in chunks:
        parts.append(f"[{c['policy']}, page {c['page']}]\n{c['text']}")
    return "\n\n".join(parts)


def generate_answer(question, chunks, client=None):
    """Ask the LLM to answer using only the given chunks."""
    if client is None:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY is not set. Run: $env:GROQ_API_KEY='gsk_...'"
            )
        client = Groq(api_key=api_key)

    context = build_context(chunks)
    user_message = f"Context:\n{context}\n\nQuestion: {question}"

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0,
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    from claimwise.chunks import chunks_document
    from claimwise.index import embed_chunks, search
    from claimwise.ingest import extract_all

    docs = extract_all()
    chunks = []
    for d in docs:
        chunks.extend(chunks_document(d))

    vectors, model = embed_chunks(chunks)

    question = "what is the coverage for dental implants in Thailand"
    print(f"QUESTION: {question}\n")

    results = search(question, chunks, vectors, model, k=3)
    top_chunks = [c for c, _ in results]

    answer = generate_answer(question, top_chunks)
    print("ANSWER:")
    print(answer)
