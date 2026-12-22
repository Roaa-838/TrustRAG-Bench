# TrustRAG-Bench

**Can a retriever return every page needed to answer a question?** A single correct page can hide a missing table, figure or second source. This benchmark keeps page retrieval, citation selection and answer evaluation separate.

## Synthetic retrieval results

Eight fictional PDFs contain 24 pages. The fixture has 55 answerable questions and 10 unanswerable questions. The table counts questions for which the ranked prefix contains **all** required pages. Only answerable questions enter this denominator.

| Ranker | Top 1 | Top 5 |
| --- | ---: | ---: |
| BM25 | 45/55 | 55/55 |
| LSA | 45/55 | 53/55 |
| BM25 + LSA | 45/55 | 53/55 |

[Original counts at depths 1, 3 and 5](https://roaa-838.github.io/assets/benchmarks/synthetic-retrieval.csv) · [Chart and evaluation details](https://roaa-838.github.io/case-studies/trustrag.html#retrieval-results)

These counts describe retrieval on the fixture. Citation-page agreement checks page IDs. Factual grounding requires checking each claim against its source. Generated-answer accuracy and appropriate abstention need separate scoring.

## Pipeline

1. Register document IDs, usage rights and physical page numbers. Extract page text and render page images.
2. Rank pages and retain per-question evidence. Optional dense and ColQwen2 adapters require separate model installations.
3. Compare ranked evidence with the labels in [scoring.py](src/trustrag/scoring.py). Review any generated claims with the [manual rubric](docs/MANUAL_REVIEW_RUBRIC.md).

## Run the offline fixture

From an activated Python 3.12 environment in the repository root:

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
python -m trustrag demo
```

Inspect `outputs/synthetic_demo/`. The demo needs no provider key. Keep real documents local unless their licenses and the intended processing permit external transmission.

[Installation, optional models and dashboard](docs/RUNBOOK.md) · [Study design](docs/CASE_STUDY.md) · [Real-document protocol](docs/REAL_BENCHMARK_PROTOCOL.md) · [Methods PDF](reports/research_report.pdf)

## Attribution

[MIT](LICENSE) covers the code. External datasets, model weights and third-party software retain their own terms.
