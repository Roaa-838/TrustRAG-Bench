# Which pages does a question need?

A document retriever can return a correct page while omitting a second page needed to interpret a table. TrustRAG-Bench tracks both any-page hits and complete evidence coverage. It extends the page rendering and visual retrieval work in [Multimodal-RAG](https://github.com/Roaa-838/Multimodal-RAG).

## Implemented workflow

The source registry records provenance and checksums. The annotation schema links a question to its documents, supporting page IDs and answerability. Retrieval produces ordered page IDs. Scoring compares those IDs with the reference set. Separate adapters handle generation, citation parsing and abstention. Automated tests cover the data contracts and retrieval metrics.

## Offline example

The synthetic suite contains eight fictional documents, 55 answerable questions and ten deliberately unanswerable questions. At depth one, BM25, latent semantic analysis and the hybrid each retrieved all required pages for 45 questions. With five pages, the corresponding counts were 55, 53 and 53. These are question counts on synthetic fixtures. Answer and citation quality require their own evaluation.

## Proposed real-document comparison

Use a licensed set of documents and freeze the document split before tuning. Compare BM25, dense SBERT retrieval, ColQwen2 visual MaxSim and reciprocal-rank fusion on the same pages and queries. Stratify by text, table, chart and multi-section evidence. Keep generation settings fixed.

Report Recall@5, MRR, nDCG@5 and complete evidence coverage. For model outputs, add exact match, token F1, abstention sensitivity and false abstentions. Test the effect of removing all supporting pages. Have reviewers assess claim support independently of citation-page matches. See the [corpus protocol](REAL_BENCHMARK_PROTOCOL.md) and [manual review rubric](MANUAL_REVIEW_RUBRIC.md).
