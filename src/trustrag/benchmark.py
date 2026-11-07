"""Locked, shared benchmark questions with retrieval and QA metrics separated."""
from __future__ import annotations
import csv
import platform
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from .schema import Benchmark
from .io import read_json, write_json
from .ingest import load_pages
from .retrievers import RetrieverSuite
from .generation import EvidenceExcerpt, GeminiGenerator, cited_ids
from .scoring import retrieval_metrics, answer_metrics, summarize_rows, supported_page_citation_accuracy


def validate_benchmark(benchmark_path: str | Path, index_dir: str | Path) -> dict:
    b = Benchmark.model_validate(read_json(benchmark_path))
    pages = load_pages(index_dir)
    ids = {p.page_id for p in pages}
    missing = sorted({e.id for q in b.questions for e in q.relevant_pages if e.id not in ids})
    if missing:
        raise ValueError(f"Benchmark gold pages absent from ingested index: {missing[:12]}")
    return {"question_count": len(b.questions), "answerable": sum(q.answerable for q in b.questions),
            "unanswerable": sum(not q.answerable for q in b.questions),
            "categories": dict(__import__("collections").Counter(q.question_type for q in b.questions)),
            "corpus_type": b.corpus_type, "reviewed_by": b.reviewed_by}


def run_benchmark(benchmark_path: str | Path, index_dir: str | Path, output_dir: str | Path,
                  systems: list[str], generator: str = "evidence_excerpt", top_ks: list[int] | None = None,
                  drop_gold: bool = False, degraded_images: bool = False,
                  dense_model: str = "sentence-transformers/all-MiniLM-L6-v2",
                  col_model: str = "vidore/colqwen2-v1.0", device: str = "auto", max_visual_pages: int = 100,
                  allow_external_api: bool = False, gemini_model: str = "gemini-2.5-flash") -> dict:
    checked = validate_benchmark(benchmark_path, index_dir)
    bench = Benchmark.model_validate(read_json(benchmark_path))
    pages = load_pages(index_dir)
    top_ks = sorted(set(top_ks or [1, 3, 5]))
    if any(k < 1 for k in top_ks):
        raise ValueError("top-k values must be >= 1")
    if generator != "none" and not top_ks:
        raise ValueError("No retrieval depths")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    if generator == "gemini":
        # No network call unless every source explicitly allows it.
        registry = read_json(Path(index_dir) / "source_registry.json")
        allowed = all(s.get("external_api_policy") == "approved_public" for s in registry)
        gen = GeminiGenerator(gemini_model, allow_external_api, allowed)
    elif generator == "evidence_excerpt":
        gen = EvidenceExcerpt()
    elif generator == "none":
        gen = None
    else:
        raise ValueError(f"Unknown generator: {generator}")

    suite = RetrieverSuite(pages, systems, dense_model, col_model, device, max_visual_pages,
         degraded_images=degraded_images, cache_dir=Path(index_dir) / "model_cache")
    rows = []
    for system in systems:
        for q in bench.questions:
            gold = [x.id for x in q.relevant_pages]
            removed = set(gold) if drop_gold else set()
            ranked, latency = suite.retrieve(system, q.question, excluded=removed)
            ranked_ids = [r["page_id"] for r in ranked]
            # Scoring against excluded pages on missing-evidence ablation is intentionally not used
            # as a retrieval quality estimate; the true labels are withheld by design.
            for top_k in top_ks:
                retrieved = ranked[:top_k]
                pred, t_gen, usage = gen.answer(q.question, retrieved) if gen else ("", 0.0, {})
                citation_ids = cited_ids(pred)
                basic = retrieval_metrics(ranked_ids, gold)
                qa = answer_metrics(pred, q.reference_answer, q.answerable) if gen and generator != "evidence_excerpt" else {
                    "exact_match": None, "token_f1": None, "correct_abstention": None}
                rows.append({
                    "question_id": q.question_id, "question_type": q.question_type, "question": q.question,
                    "answerable": q.answerable, "reference_answer": q.reference_answer,
                    "system": system, "top_k": top_k, "generator": generator,
                    "prediction": pred, "gold_page_ids": gold,
                    "retrieved_page_ids": [r["page_id"] for r in retrieved],
                    "retrieval_hit_at_k": float(any(r["page_id"] in gold for r in retrieved)) if gold and not drop_gold else None,
                    "retrieval_recall_at_k": (sum(r["page_id"] in gold for r in retrieved) / len(gold)) if gold and not drop_gold else None,
                    "cited_page_ids": citation_ids,
                    "citation_page_agreement": supported_page_citation_accuracy(q.answerable, citation_ids, gold)
                        if generator == "gemini" else None,
                    "retrieval_latency_s": round(latency, 6),
                    "generation_latency_s": round(t_gen, 6),
                    "drop_gold": drop_gold, "degraded_images": degraded_images,
                    "retrieval_score_valid": not drop_gold,
                    **({k: None for k in basic} if drop_gold else basic), **qa, "usage": usage,
                })
    aggregations = []
    groupings = defaultdict(list)
    for row in rows:
        groupings[(row["system"], row["top_k"], "all")].append(row)
        groupings[(row["system"], row["top_k"], row["question_type"])].append(row)
    for (system, top_k, category), group_rows in sorted(groupings.items()):
        aggregations.append({"system": system, "top_k": top_k, "category": category,
                            **summarize_rows(group_rows)})
    metadata = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(), "python": sys.version,
        "platform": platform.platform(), "benchmark": str(benchmark_path), "index": str(index_dir),
        "provenance": checked, "systems": systems, "top_k": top_ks, "generator": generator,
        "drop_gold": drop_gold, "degraded_images": degraded_images, "n_pages": len(pages),
        "n_records": len(rows), "data_status": (
            "SYNTHETIC_SMOKE_TEST_NOT_A_RESEARCH_FINDING" if bench.corpus_type == "synthetic" else
            "UNVERIFIED_UNTIL_MANUAL_QA_REVIEW"),
        "grounding_status": "Not claim-level assessed; requires independent manual review",
        "selected_models": {"dense": dense_model, "visual": col_model, "generator": gemini_model if generator == "gemini" else generator},
    }
    write_json(out / "per_question.json", rows)
    write_json(out / "summary.json", {"metadata": metadata, "aggregates": aggregations})
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(aggregations[0]) if aggregations else [])
        if aggregations:
            writer.writeheader()
            writer.writerows(aggregations)
    with (out / "manual_review_template.csv").open("w", newline="", encoding="utf-8") as file:
        fields = ["question_id", "system", "top_k", "claim_grounded_by_source",
                  "answer_correct", "citation_correct", "failure_type", "reviewer", "notes"]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fields})
    return {"output_dir": str(out), "rows": len(rows), "questions": len(bench.questions),
            "systems": systems, "data_status": metadata["data_status"]}
