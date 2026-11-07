# TrustRAG-Bench

**Benchmarking reliable multimodal retrieval and evidence-grounded reasoning over complex PDF documents**

[![Offline unit tests](https://github.com/Roaa-838/TrustRAG-Bench/actions/workflows/tests.yml/badge.svg)](https://github.com/Roaa-838/TrustRAG-Bench/actions/workflows/tests.yml)

> **Research status: IMPLEMENTED BENCHMARK FRAMEWORK; REAL-WORLD STUDY PENDING.**
>
> The included 8-document / 65-question corpus is **entirely fictional and synthetic**. It verifies ingestion, evaluation, metrics and reporting. **Its scores are NOT real-world model performance results.** No claim-level grounding validation has been completed. External models require installation and real execution. Do not present a software smoke test as a published research result.

## Research question

When PDFs contain text, tables, charts and figures, which retrieval methods locate the correct evidence most reliably, and can an answer generator abstain when the necessary evidence is unavailable?

## What is implemented

| Component | Method | Status |
|---|---|---|
| PDF ingestion | PyMuPDF text extraction + per-page PNG rendering | Implemented, local tests passed |
| Source provenance | License/permission registry, file SHA256, duplicate detection | Implemented, local tests passed |
| Lexical retriever | BM25 (page-level) | Implemented, local tests passed |
| Neural dense retriever | `sentence-transformers/all-MiniLM-L6-v2` | Implemented adapter; download and real-model run required |
| Visual multimodal retriever | ColQwen2 / ColPali-style MaxSim | Implemented adapter; heavy GPU verification required |
| Hybrid | BM25 + neural dense, reciprocal rank fusion (RRF) | Implemented; requires neural dense model |
| Offline smoke baseline | TF-IDF + LSA (`lsa`) and BM25 + LSA (`hybrid_lsa`) | Implemented and tested; **NOT SBERT/ColQwen2** |
| Retrieval metrics | Hit@1, Recall@1, Recall@5, MRR, nDCG@5, retrieval recall@k | Implemented, tested |
| Generator | Gemini VLM, opt-in only for explicitly approved public documents | Adapter implemented; requires service/API access |
| Generator-free diagnostic | Evidence excerpt (not an answering model) | Implemented, tested |
| QA metrics | Normalized exact match, token F1, abstention accuracy | Implemented for actual generator output |
| Citation metrics | Cited-page agreement with gold evidence pages | Implemented; **NOT factual grounding** |
| Ablations | `top-k=1,3,5`, remove gold evidence, degraded page images | Implemented; expensive modes not yet field tested |
| Reproducibility | Pydantic schema, source hashes, configs, JSON/CSV, CI tests | Implemented, local tests passed |
| Dashboard | Streamlit local results viewer | Implemented; optional app dependency |
| Manual grounding | Reviewer worksheet template | Manual work **required**; no fabricated scores |

## Architecture

```mermaid
flowchart TD
 A[Licensed public PDFs + source registry] --> B[Validated PyMuPDF ingestion]
 B --> C[Page text + images + hashes]
 C --> D[BM25 lexical]
 C --> E[SBERT neural dense]
 C --> F[ColQwen2 visual MaxSim]
 D --> G[BM25 + Dense RRF hybrid]
 E --> G
 D --> H[Common ranked evidence pages]
 E --> H
 F --> H
 G --> H
 H --> I[Evidence-page retrieval scoring]
 H --> J[Same optional QA generator]
 J --> K[Answer quality + abstention]
 K --> L[Human claim-grounding review]
 I --> M[Results charts and research report]
 L --> M
```

## 1. Windows 10/11 installation (Python 3.12)

Extract the project ZIP to `D:\TrustRAG-Bench`, open **PowerShell**:

```powershell
cd 'D:\TrustRAG-Bench'
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e '.[dev]'
.\.venv\Scripts\python.exe -m pytest -q
```

Use `.\.venv\Scripts\python.exe -m trustrag` if the installed `trustrag` command isn't available on your PATH.

### Offline end-to-end smoke test: no API key or GPU

```powershell
.\.venv\Scripts\python.exe -m trustrag demo
```

This generates **8 original fictional PDF documents**, each with a text page, a table page and a raster chart page, and **65 deterministic questions**:

| Category | Questions |
|---|---:|
| Text | 15 |
| Table | 15 |
| Figure | 15 |
| Multi-section | 10 |
| Unanswerable | 10 |
| Total | **65** |

This runs `bm25`, `lsa`, and `hybrid_lsa` (not the expensive neural or visual models), creates `outputs/synthetic_demo/summary.csv`, `per_question.json`, figures and a PDF report. **The demo does not run a genuine generative QA model; answer metrics and hallucination rates are deliberately not computed.**

Inspect results:

```powershell
.\.venv\Scripts\python.exe -m trustrag status
.\.venv\Scripts\python.exe -m trustrag report --run outputs/synthetic_demo --out outputs/synthetic_demo/run_report.pdf
```

### Optional dashboard

```powershell
.\.venv\Scripts\python.exe -m pip install -e '.[app]'
.\.venv\Scripts\python.exe -m streamlit run src/trustrag/app.py
```

## 2. Build a REAL benchmark (not included yet)

Read [Real-world benchmark protocol](docs/REAL_BENCHMARK_PROTOCOL.md).

1. Choose **8-12 actual publicly accessible PDF reports** and verify their individual licenses permit your intended analysis. Avoid paywalled or restricted documents.
2. Download them yourself to `data/raw/public/` (which is gitignored).
3. Copy `data/real_sources_TEMPLATE.json` to `data/real_sources.json`, provide a unique `doc_id`, actual file path, verified report URL, license and permission for each PDF. Set `external_api_policy` to `never` unless external transmission is independently permitted and you actively decide to opt in.
4. Ingest and inspect the manifest:

```powershell
.\.venv\Scripts\python.exe -m trustrag ingest --registry data/real_sources.json --index data/index/real
```

5. Make `data/real_benchmark.json` using the schema in `data/real_benchmark_TEMPLATE.json`. **Manually inspect each evidence page and answer.** Aim for 65 questions (15 text, 15 tables, 15 figures, 10 multi-section, 10 unanswerable).
6. Cross-check page numbers, and run:

```powershell
.\.venv\Scripts\python.exe -m trustrag validate --benchmark data/real_benchmark.json --index data/index/real
```

**Page numbers are one-based physical PDF page numbers**, not printed page numbers or zero-based indices. Evidence labels use `doc_id:p001` etc. The annotation file must not be copied from fictional examples as if it were independently reviewed.

**Data safety:** `data/raw/`, `data/index/` and `outputs/` are excluded from Git. Before publishing selected real benchmark labels or report screenshots, verify that their redistribution is lawful. Be mindful of prompt injection in untrusted PDFs, and never place API secrets in commits.

## 3. Compare the requested four retrieval methods

Neural sentence embeddings:

```powershell
.\.venv\Scripts\python.exe -m pip install -e '.[dense]'
.\.venv\Scripts\python.exe -m trustrag run --benchmark data/real_benchmark.json --index data/index/real --output outputs/real_bm25_dense --systems bm25,dense,hybrid --generator none
```

This uses the **same gold questions** for BM25, neural dense and RRF hybrid. `--generator none` measures retrieval only, not generated answer accuracy.

ColQwen2 (large multimodal model; preferably run on suitable cloud GPU):

```powershell
.\.venv\Scripts\python.exe -m pip install -e '.[visual]'
.\.venv\Scripts\python.exe -m trustrag run --benchmark data/real_benchmark.json --index data/index/real --output outputs/real_visual --systems colqwen2 --generator none --max-visual-pages 100
```

The visual adapter **does not silently substitute BM25 or LSA** if ColQwen2 fails. It may require model-specific package compatibility or GPU changes on your hardware. On an RTX 3050 laptop, prefer retrieval of 20-30 pages to verify compatibility, then move the full run to Kaggle/Colab or another permitted GPU environment. ColQwen2 is designed for visual document-page retrieval, and correct model weights/cache access are necessary. As with your original Multimodal-RAG project, its MaxSim scores are not calibrated probabilities.

For a full four-system run (after all optional dependencies work):

```powershell
.\.venv\Scripts\python.exe -m trustrag run --benchmark data/real_benchmark.json --index data/index/real --output outputs/real_all --systems bm25,dense,colqwen2,hybrid --generator none
```

### Retrieval depth / ablation experiments

```powershell
# Select top-1, top-3, and top-5 by default.
.\.venv\Scripts\python.exe -m trustrag run --benchmark data/real_benchmark.json --index data/index/real --output outputs/real_k --systems bm25,dense,hybrid --generator none --top-k 1,3,5

# Drop every known gold evidence page before generation. Results are flagged as an ablation,
# and ordinary retrieval metrics are not calculated against the intentionally removed gold.
.\.venv\Scripts\python.exe -m trustrag run --benchmark data/real_benchmark.json --index data/index/real --output outputs/removed_gold --systems bm25,dense,hybrid --generator none --drop-gold-evidence

# Low-resolution + blur on ColQwen2 *page images only* (text retrievers unaffected).
.\.venv\Scripts\python.exe -m trustrag run --benchmark data/real_benchmark.json --index data/index/real --output outputs/degraded_visual --systems colqwen2 --generator none --degrade-images
```

The original PDF is never modified by the degradation experiment. Missing-evidence ablations test answer behavior only when you use an actual generator; the evidence-excerpt diagnostic alone cannot establish QA reliability.

## 4. Answer generation and responsible external API opt-in

**Default:** Retrieval-only (`--generator none`) or local evidence excerpt (`--generator evidence_excerpt`). The evidence excerpt is intentionally **not** treated as a question-answering model and receives **no EM/F1 credit**.

For **explicitly approved public content only**, set `external_api_policy` to `approved_public` for **every source** in the registry, re-ingest so the policy is recorded in `data/index/real/source_registry.json`, and run the optional Gemini step:

```powershell
.\.venv\Scripts\python.exe -m pip install -e '.[genai]'
$env:GEMINI_API_KEY = 'PASTE_YOUR_PRIVATE_API_KEY_HERE'  # Keep out of Git.
.\.venv\Scripts\python.exe -m trustrag run --benchmark data/real_benchmark.json --index data/index/real --output outputs/real_qa --systems bm25,dense,hybrid --generator gemini --allow-external-api --gemini-model gemini-2.5-flash
```

The system sends both extracted PDF text and images of the retrieved pages. **Do not use this for private, credentialed, patient, personal, or unapproved content.** Check current provider terms, model availability and costs independently. Network calls may incur charges.

The program requests `[doc_id:p001]` citations. Its citation-page agreement metric only checks agreement with annotated evidence pages; it is **not** a proof that the answer's claims are supported. Fill `manual_review_template.csv` with independent human assessments to measure factual grounding. See [Review rubric](docs/MANUAL_REVIEW_RUBRIC.md).

## 5. Research evaluation and artifacts

| Metric | Definition and caveat |
|---|---|
| Hit@1 | 1 if highest-ranked page is among annotated gold pages; otherwise 0 |
| Recall@1, Recall@5 | Fraction of all annotated relevant pages returned within top 1 or 5 |
| MRR | Reciprocal rank of first relevant page |
| nDCG@5 | Binary relevance discounted by retrieval rank |
| Recall@k (per run depth) | Fraction of annotated relevant pages among pages sent to the generator |
| Normalized EM + token F1 | String overlap with manually verified reference; for actual QA generator only |
| Abstention accuracy | Exact detection of prescribed abstention for unanswerable questions |
| Cited-page agreement | Fraction of cited page IDs present among gold pages; NOT factual grounding |
| Human grounded-claim rate | **Not calculated automatically**; reviewer must assess each substantive claim |
| Retrieval/generation latency | Observed wall-clock timings; not hardware-normalized |
| API cost | Not reported unless prices are independently established; usage token counts may be recorded |

Export charts and report for any finished run:

```powershell
.\.venv\Scripts\python.exe -m trustrag report --run outputs/real_all --out outputs/real_all/research_report.pdf
```

The PDF report includes explicit methodology/limitation labels and does not invent results. Keep `reports/research_report.pdf` as a **methodology draft** until you have a valid real benchmark and approved experiment findings.

## 6. Project layout

```text
TrustRAG-Bench/
├── README.md
├── pyproject.toml
├── requirements.txt
├── run_windows.ps1
├── configs/benchmark.yaml
├── src/trustrag/
│   ├── cli.py                  # Command-line entry point
│   ├── demo.py                 # Original synthetic PDFs + 65 labels
│   ├── ingest.py               # Validated source ingestion
│   ├── schema.py               # Pydantic schemas
│   ├── retrievers.py           # BM25, SBERT, ColQwen2 MaxSim, RRF, LSA demo
│   ├── generation.py           # Evidence excerpt + opt-in Gemini
│   ├── scoring.py              # Retrieval, QA, abstention metrics
│   ├── benchmark.py            # Shared-question comparison
│   ├── charts.py               # CSV, charts, PDF exports
│   └── app.py                  # Local dashboard
├── data/
│   ├── real_sources_TEMPLATE.json
│   └── real_benchmark_TEMPLATE.json
├── notebooks/
├── docs/
│   ├── REAL_BENCHMARK_PROTOCOL.md
│   ├── MANUAL_REVIEW_RUBRIC.md
│   ├── GOVERNANCE_APPENDIX.md
│   └── CASE_STUDY.md
├── tests/
├── reports/research_report.pdf  # Methodology draft, NO empirical results
└── .github/workflows/tests.yml
```

## 7. Intended academic positioning

- **Paris-Saclay DKAI:** evidence-grounded reasoning, multimodal knowledge retrieval, explainable limitations.
- **Paris-Saclay AI:** benchmark methodology, representation comparisons, hallucination vs abstention.
- **Lille Data Science:** statistics, reproducibility, clearly defined evaluation protocol.
- **DEAI / EDISS:** data validation, pipeline engineering, testing, error analysis, measurable efficiency.
- **CNAM AI4CI:** retrieval integrations, end-to-end AI engineering, performance measurement.
- **EMILDAI:** provenance, governance, human oversight and auditable evidence (not legal compliance claims).

**Suggested CV bullet (once real benchmarking is completed):**

> Designed and evaluated a multimodal document retrieval benchmark across [N] independently annotated questions and [M] public PDF reports; compared BM25, sentence-transformer embeddings, ColQwen2 MaxSim and RRF fusion using Recall@5, MRR, evidence-page agreement and abstention behavior, with [measured finding].

**Until then, accurately say:**

> Developed a reproducible research framework for multimodal PDF retrieval and evidence-grounded QA, implementing four retrieval adapters, Pydantic-validated document ingestion, retrieval/abstention metrics, controlled ablations and automated tests.

## 8. Reusing your existing Multimodal-RAG project

This is a separate research benchmark rather than an uncredited replacement of the original project. It follows the original project's ColQwen2 visual embedding + MaxSim architecture, while adding lexical/dense baselines, standardized annotations, missing-evidence ablations, and scientific reporting. Your original implementation remains at [Roaa-838/Multimodal-RAG](https://github.com/Roaa-838/Multimodal-RAG). Do not claim original implementation of imported models, benchmark documents, or teammates' code.

## 9. Reproducibility and honest limitations

- Synthetic fixtures are for software tests only, not performance claims.
- Figure questions often require visually reading rasterized charts; text-only methods may be disadvantaged by design.
- All methods receive the same questions; the optional generator should be identical across methods.
- If a model cannot load, the program raises an error instead of silently substituting a different retriever.
- Page-level labels can be incomplete or ambiguous; independently audit a sample of annotations.
- Gold-page removal does not guarantee no remaining page repeats the same answer; manually check leakage.
- The project does not establish legal compliance, clinical reliability, a peer-reviewed research finding, or real-world superiority.

## Attribution

Author and experiment development: Roaa Raafat. Foundation inspired by the author's existing Multimodal-RAG academic project. Uses open-source packages per their own licenses. Public PDF sources and licenses must be documented individually in the real data registry.

Project code license: MIT; see `LICENSE`.
