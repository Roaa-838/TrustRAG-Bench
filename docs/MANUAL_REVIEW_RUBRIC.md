# Manual answer grounding rubric

**Automatic citation overlap is not factual grounding.** The benchmark emits `manual_review_template.csv` to fill with human judgments.

For each system, top-k, and question:

| Field | Allowed values | Meaning |
|---|---|---|
| claim_grounded_by_source | yes / partial / no / not_applicable | Are each substantive claim and calculation supported by cited accessible evidence? |
| answer_correct | yes / partial / no / not_applicable | Is the answer correct given the reference document? |
| citation_correct | yes / partial / no / missing | Do cited pages contain required evidence? |
| failure_type | retrieval_miss / OCR_failure / figure_misread / unsupported_fact / wrong_citation / abstention_failure / other | Dominant failure |
| reviewer | actual reviewer identifier | Who reviewed it |
| notes | plain text | Short explanation with specific page IDs |

Two separate annotators are preferable for a subset. Record inter-annotator agreement if measured. If only one reviewer is available, state that limitation. For each answer include factual-support judgments of core claims rather than using lexical similarity as a proxy.

**Rubric example:** An answer has the right number but cites an unrelated page. `answer_correct=yes`, `citation_correct=no`; support is not automatically established.

No medical data should be used without applicable authorization. No legal compliance is implied by these checks.
