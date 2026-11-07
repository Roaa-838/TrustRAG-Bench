# TrustRAG-Bench: Research case study

**Research status:** framework implemented; empirical real-world evaluation pending.

## Research question

How do lexical, neural dense, late-interaction visual and hybrid retrieval methods differ in their ability to locate evidence on text, table, chart and multi-section PDF pages? How does source removal change answer-generation behavior?

## Existing foundation and contribution

This project extends the author's existing Multimodal-RAG assignment architecture (PyMuPDF page rendering, ColQwen2 MaxSim retrieval, Gemini document QA). New components include a validated source registry, BM25/dense/hybrid baselines, standardized evidence-page annotations, retrieval and abstention scoring, controlled ablations, offline synthetic fixtures, automated tests, an optional local dashboard, and a protocol for independent review.

## Methodology

Corpus unit: whole page. Fixed benchmark questions. Four retrieval systems: BM25, SBERT cosine similarity, ColQwen2 visual MaxSim, BM25+SBERT RRF. Metrics include Recall@5, MRR, nDCG@5, EM/token F1 for real QA generator runs, and abstention accuracy on unanswerables. Claim grounding requires separate human assessment.

## Verified implementation evidence

The provided test suite validates schema constraints, metric definitions, ranked retrieval behavior, evidence removal, ingestion, duplicate prevention and the end-to-end synthetic fixture pipeline. This is an engineering validation result, not a comparative research finding.

## Experimental results

**No real-world comparative results have yet been established.** Synthetic benchmark statistics may be generated to check tool functionality but must never be presented as factual claims about model quality on independent public reports.

## Limitations and next steps

1. Collect 8-12 licensed public PDFs and independently verify 65 evidence-labeled questions.
2. Execute SBERT and ColQwen2 actual model inference on the same corpus; disclose hardware and memory constraints.
3. Use one fixed QA generator where external transmission is authorized, record exact model configuration and costs.
4. Conduct manual grounding review and analyze figure-specific errors and evidence-removal abstention.
5. Publish aggregate real results with full methodology and reproducible commands.

## Scholarship relevance

- Paris-Saclay DKAI: grounded reasoning and knowledge retrieval.
- Lille/DEAI/EDISS: benchmark construction, data quality, software reproducibility.
- CNAM: AI integration and system performance.
- EMILDAI: transparent provenance and human oversight.
