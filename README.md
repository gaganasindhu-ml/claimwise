# ClaimWise

**Ask questions about Indian health insurance policies. Every answer cites the clause it came from, or says it doesn't know.**

![Python](https://img.shields.io/badge/python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/app-Streamlit-ff4b4b)
![Status](https://img.shields.io/badge/status-prototype-orange)

**[Live demo](https://claimwise-lkhrwbupq6tmetv3tn83bs.streamlit.app/)** · [Results](#results) · [Limitations](#limitations) · [Run locally](#run-locally)

---

## Why this exists

Health insurance policies are long, dense PDFs, and the answers people need (waiting periods, exclusions, sub-limits) are buried in clauses that look almost identical across insurers. ClaimWise is a retrieval-augmented QA system that finds the relevant clause and answers **with a citation you can check**.

**Example — an in-scope question**

> **Q:** What is the waiting period for pre-existing diseases under Easy Health?
>
> **A:** The waiting period for pre-existing diseases under the Easy Health policy is 3 years (36 months of continuous coverage).
>
> 📄 *hdfc-easy-health, page 13 — Pre-Existing Diseases, Code Excl01*

**Example — an out-of-scope question**

> **Q:** What is the coverage for dental implants in Thailand?
>
> **A:** I don't have enough information in the provided policies to answer that.
>
> ⚠️ *No relevant clause found in the indexed policies.*

## Results

Evaluated on a hand-verified **35-question golden set** across **16 policy documents**.

| Metric | Top-1 | Top-3 |
|---|---|---|
| Exact page match | 48.6% | 77.1% |
| Answer found in chunk | 48.6% | 71.4% |

**The right clause is in the top 3 for 77% of questions.**

> The golden set is small (35 questions), so treat these numbers as directional. One question moves the score by about 2.9 points.

## Features

- **Clause-level citations.** Every answer names the policy, page and section.
- **Refuses when it doesn't know.** Out-of-scope questions get an explicit "I don't have enough information" instead of an invented answer.
- **Policy-aware retrieval.** If the question names a policy ("under Easy Health"), search is restricted to that document.
- **Verified evaluation.** The golden set was drafted with AI, then every entry was checked against the source PDFs using a verification script (which itself had a bug that was found and fixed).

## How it works

```mermaid
flowchart LR
    A[PDFs] --> B[ingest.py<br/>strip headers]
    B --> C[chunks.py<br/>split at clause headings]
    C --> D[index.py<br/>bge-small embeddings]
    E[Question] --> F{Policy named?}
    F -->|yes| G[Filter to that policy]
    F -->|no| H[Search all policies]
    D --> G
    D --> H
    G --> I[generate.py<br/>top-3 chunks to Groq]
    H --> I
    I --> J[Cited answer or refusal]
```

| Stage | What it does |
|---|---|
| `ingest.py` | Reads PDFs, strips running headers/footers |
| `chunks.py` | Splits at clause headings, attaches policy/page/section metadata |
| `index.py` | Embeds chunks with `BAAI/bge-small-en-v1.5`, prefixing policy and insurer name |
| `generate.py` | Retrieves top-3 chunks, asks Groq `gpt-oss-20b` for a cited answer |
| `evaluate2.py` | Scores retrieval against the golden set |

## What didn't work (and how it was fixed)

Retrieval started at 2.9% and improved through diagnosis, not guesswork.

| Problem | Diagnosis | Fix | Top-1 |
|---|---|---|---|
| 2.9% baseline | 8 insurers write near-identical clauses | Prepend policy name to embedded text | 11.4% |
| Still low | 75 documents indexed, only 16 tested; many duplicates | Dedupe, scope corpus to 16 docs | 17.1% |
| Page drift | Chunks bundled 3-5 clauses each | Split at clause headings | 20.0% |
| Metric understated | Same answer appears on several pages | Added "answer found in chunk" metric | 40.0%* |
| Wrong insurer | Questions named a policy, search ignored it | Policy-aware filtering | 48.6% |
| Truncated embeddings | MiniLM caps at 256 tokens | Switched to bge-small (512 tokens) | 48.6% / 77.1% top-3 |

\*Measured with the "answer found" metric rather than exact page match.

## Limitations

- **Negation is hard.** "Is mental illness covered?" fails for 5 of 35 questions, because embedding models struggle to separate "covered" from "excluded". Hybrid search (BM25) or a re-ranker would help.
- **Tables are extracted as plain text.** Benefit and sub-limit tables lose their structure.
- **Cross-policy questions are not evaluated.** Questions like "what is the waiting period at each insurer?" need multiple sources and a different metric.
- **Small eval set.** 35 questions is enough to guide development, not to claim precise accuracy.

## Roadmap

- [ ] Hybrid retrieval (BM25 + dense) and a cross-encoder re-ranker
- [ ] Table-aware PDF extraction
- [ ] Evaluation for refusal behaviour (precision/recall on out-of-scope questions)
- [ ] Multi-policy comparison questions
- [ ] Expand golden set beyond 35 questions

## Run locally

**Prerequisites:** Python 3.10+, a [Groq API key](https://console.groq.com)

```bash
git clone https://github.com/gaganasindhu-ml/claimwise.git
cd claimwise

python -m venv .venv
source .venv/bin/activate          # macOS/Linux
.venv\Scripts\Activate.ps1         # Windows PowerShell

pip install -r requirements.txt

export GROQ_API_KEY="gsk_your_key_here"      # macOS/Linux
$env:GROQ_API_KEY="gsk_your_key_here"        # Windows PowerShell

python -m claimwise.index          # rebuilds data/processed/
python evaluate2.py                # scores retrieval
streamlit run app.py               # opens the app
```

The policy PDFs and the pre-built index are already in the repo, so the app runs without rebuilding.

## Project structure

```
claimwise/
├── src/claimwise/              # the package
│   ├── __init__.py
│   ├── ingest.py               # PDF to clean text
│   ├── chunks.py               # text to chunks with metadata
│   ├── index.py                # chunks to embeddings + search
│   └── generate.py             # retrieval + LLM answer
├── tests/                      # 6 unit tests
│   ├── test_ingest.py
│   └── test_chunks.py
├── golden/                     # evaluation data
│   ├── claims-rag-golden-set-50.csv
│   └── golden_set.json
├── data/
│   ├── raw/policies/           # 16 policy PDFs
│   └── processed/              # chunks.json + vectors.npy
├── docs/
│   └── decision_log.md         # design decisions and why
├── app.py                      # Streamlit frontend
├── evaluate2.py                # retrieval evaluation
├── check_golden.py             # verifies golden-set page numbers
├── convert_golden.py           # CSV to JSON
├── requirements.txt
└── pytest.ini
```

## Tech stack

Python · `BAAI/bge-small-en-v1.5` · Groq (`gpt-oss-20b`) · Streamlit · PyMuPDF

## Disclaimer

ClaimWise is a research prototype. It is **not** insurance or legal advice. Always confirm against your official policy document or insurer.

## License

MIT — see [LICENSE](LICENSE).
