# TrustRAG-Bench runbook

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

## PowerShell setup
Run these commands from the repository root.
```powershell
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

## 2. Prepare a licensed corpus

Read [Real-world benchmark protocol](../docs/REAL_BENCHMARK_PROTOCOL.md).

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

## 3. Compare retrieval methods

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
# Set GEMINI_API_KEY privately in the process environment before this step.
.\.venv\Scripts\python.exe -m trustrag run --benchmark data/real_benchmark.json --index data/index/real --output outputs/real_qa --systems bm25,dense,hybrid --generator gemini --allow-external-api --gemini-model gemini-2.5-flash
```

The system sends both extracted PDF text and images of the retrieved pages. **Do not use this for private, credentialed, patient, personal, or unapproved content.** Check current provider terms, model availability and costs independently. Network calls may incur charges.

The program requests `[doc_id:p001]` citations. Its citation-page agreement metric only checks agreement with annotated evidence pages; it is **not** a proof that the answer's claims are supported. Fill `manual_review_template.csv` with independent human assessments to measure factual grounding. See [Review rubric](../docs/MANUAL_REVIEW_RUBRIC.md).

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

Archive the run configuration, per-question outputs and the generated report together.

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
├── reports/research_report.pdf  # Evaluation protocol
└── .github/workflows/tests.yml
```

## Attribution

Author and experiment development: Roaa Raafat. Foundation inspired by the author's existing Multimodal-RAG academic project. Uses open-source packages per their own licenses. Public PDF sources and licenses must be documented individually in the real data registry.

Project code license: MIT; see `LICENSE`.
