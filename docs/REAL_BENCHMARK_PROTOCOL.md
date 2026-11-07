# Real-world 65-question benchmark protocol

**Status:** Research protocol, not completed dataset.

## 1. Corpus and licensing

- Select 8-12 public PDF reports that explicitly permit your intended local research use. Prefer a coherent domain (e.g. open-access energy, climate, education and digital-policy reports) and document years. Avoid restricted financial or personal data.
- Inspect each report's official host page and its PDF footer for license terms. A URL being publicly viewable does not imply free redistribution or model-provider transmission.
- Record exact origin, version, access date, license and permission in `data/real_sources.json`.
- Keep input PDFs and renderings in gitignored paths; publish a public reproduction script or source registry without restricted files when allowed.
- Include at least 3 figure-heavy and 3 table-heavy reports; avoid synthetic figures in the research dataset.

## 2. Fixed 65-question annotation plan

| Category | Count | Gold evidence |
|---|---:|---|
| Textual fact | 15 | Correct document and one or more physical pages |
| Tables | 15 | Page containing the original table |
| Figures / charts | 15 | Page containing original figure, sometimes multiple pages |
| Multi-section reasoning | 10 | Every page required for the answer |
| Unanswerable | 10 | Empty `relevant_pages` |

For each record, store `question_id`, `question_type`, `question`, `reference_answer`, `answerable`, `relevant_pages`, `source_document`, and `annotation_method`. `source_document` is for stratified analysis and annotation only; it is NEVER passed to the retriever or generator.

**Important:** Use one-based physical PDF page numbers and stable `doc_id:p001` identifiers. A PDF printed page 12 may be physical page 15; manually check.

## 3. Independent review

1. Annotator A drafts each question and answer directly from a document, recording supporting pages.
2. Annotator B independently checks at least a stratified sample or, ideally, all records.
3. Resolve disagreements and maintain an error log; do not mark all 65 as manually reviewed if this didn't happen.
4. For unanswerables, inspect the full corpus to verify that answers are absent, not merely absent from the expected document.
5. For multi-section questions, list *every* required page. Handle duplicate occurrences consistently.
6. Do not pass the reference answer or reference page IDs into retrieval/generation calls.
7. Freeze an annotation version and commit SHA before experimentation.

## 4. Document-type confounds

Text extractors may retrieve characters from some charts and figures. Raster-only chart pages may have no text to match. Report text-layer density per category and consider stratified evaluation instead of a single aggregate headline number.

## 5. Experiment protocol

- All methods retrieve whole pages (not unequal chunk granularities).
- Same 65 questions and same top-k values, with a fixed corpus.
- Same generator, temperature, and prompt style for all retrieval methods.
- RRF default rank constant 60. Show at least BM25, dense SBERT, visual ColQwen2, hybrid BM25+SBERT.
- Primary retrieval outcomes: Recall@5, MRR, nDCG@5, by question category.
- Primary QA outcomes: exact/semantic answer check, abstention accuracy, evidence support judged manually.
- Ablation A: k in {1,3,5}. Ablation B: remove annotated gold evidence before retrieving. Ablation C: downsample/blur page images for visual retrieval. All ablations must be separately labeled and based on genuine runs.
- Analyze costs and latency with fixed hardware/API pricing and clear reporting.

## 6. Statistical caution

65 questions is a small pilot. Report exact sample sizes, paired per-question differences, and uncertainty if appropriate. Do not claim superiority or significance based on a single synthetic smoke test.

## 7. Suggested public deliverables

- `docs/CASE_STUDY.md` with research question, method, measured results, limitations.
- `results/public_summary.csv` containing only aggregates after licensing/privacy review.
- `figures/` clear chart comparison, non-sensitive examples and failure types.
- 2-4-page research report with transparent provenance. No invented or literature-only results labeled as your own.
