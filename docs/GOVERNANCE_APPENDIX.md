# Research governance and auditability

This appendix explains data-handling choices relevant to data governance and responsible AI study; it does not constitute legal advice or a regulatory-compliance certification.

1. **Source provenance:** every real PDF must have an exact official source URL, access permission, declared license and cryptographic file hash.
2. **Traceable evidence:** every scored question includes stable evidence page IDs; retrieved citations and model-generated citations are scored separately.
3. **Information minimization:** retrieved data is kept in local, gitignored output folders. Do not ingest restricted, personal or medical reports without appropriate authorization.
4. **External processing:** Google GenAI is opt-in. All sources must explicitly be marked approved public for external transmission, and the command must include `--allow-external-api`.
5. **Human oversight:** manually review claim-level support, citations and abstentions. Automatic page-hit scores cannot substitute for expert fact-checking.
6. **Failure disclosure:** distinguish retrieval miss, missing-evidence hallucination, figure misinterpretation, unsupported citations and incomplete source annotations.
7. **Reproducibility:** keep model IDs, code version, execution date, annotation protocol, hyperparameters and page hashes.
8. **Accountability:** project code is an experimental benchmark, not a production safety guarantee.
