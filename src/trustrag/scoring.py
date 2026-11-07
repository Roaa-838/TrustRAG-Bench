"""Correctly named retrieval, answer and abstention metrics."""
from __future__ import annotations
import math
import re
from collections import Counter

ABSTAIN = "Not found in the provided pages."


def normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold(), flags=re.UNICODE))


def token_f1(prediction: str, reference: str) -> float:
    a, b = normalize(prediction).split(), normalize(reference).split()
    if not a or not b:
        return float(a == b)
    overlap = sum((Counter(a) & Counter(b)).values())
    if not overlap:
        return 0.0
    p, r = overlap / len(a), overlap / len(b)
    return 2 * p * r / (p + r)


def is_abstention(text: str) -> bool:
    return normalize(text) == normalize(ABSTAIN)


def retrieval_metrics(ranking: list[str], relevant: list[str], k: int = 5) -> dict:
    relevant_set = set(relevant)
    if not relevant_set:
        return {"hit_at_1": None, "recall_at_1": None, "recall_at_5": None, "mrr": None, "ndcg_at_5": None}
    ranks = [i + 1 for i, page in enumerate(ranking) if page in relevant_set]
    num_in_1 = sum(page in relevant_set for page in ranking[:1])
    num_in_5 = sum(page in relevant_set for page in ranking[:5])
    dcg = sum(1 / math.log2(i + 2) for i, page in enumerate(ranking[:k]) if page in relevant_set)
    idcg = sum(1 / math.log2(i + 2) for i in range(min(len(relevant_set), k)))
    return {
        "hit_at_1": float(bool(num_in_1)),
        "recall_at_1": num_in_1 / len(relevant_set),
        "recall_at_5": num_in_5 / len(relevant_set),
        "mrr": 1 / min(ranks) if ranks else 0.0,
        "ndcg_at_5": dcg / idcg if idcg else 0.0,
    }


def answer_metrics(prediction: str, reference: str, answerable: bool) -> dict:
    if not answerable:
        return {"exact_match": None, "token_f1": None, "correct_abstention": is_abstention(prediction)}
    return {"exact_match": float(normalize(prediction) == normalize(reference)),
            "token_f1": token_f1(prediction, reference), "correct_abstention": None}


def summarize_rows(rows: list[dict]) -> dict:
    if not rows:
        return {"n": 0}
    numeric = ("hit_at_1", "recall_at_1", "recall_at_5", "mrr", "ndcg_at_5",
               "exact_match", "token_f1", "retrieval_hit_at_k", "retrieval_recall_at_k",
               "retrieval_latency_s", "generation_latency_s")
    out = {"n": len(rows), "answerable_n": sum(bool(r.get("answerable")) for r in rows),
           "unanswerable_n": sum(not bool(r.get("answerable")) for r in rows)}
    for key in numeric:
        vals = [r[key] for r in rows if isinstance(r.get(key), (int, float)) and not isinstance(r.get(key), bool)]
        out[key] = round(sum(vals) / len(vals), 6) if vals else None
    neg = [r["correct_abstention"] for r in rows if r.get("correct_abstention") is not None]
    out["abstention_accuracy"] = round(sum(neg) / len(neg), 6) if neg else None
    return out


def supported_page_citation_accuracy(answerable: bool, cited_page_ids: list[str], relevant_pages: list[str]):
    """Evidence-page annotation agreement; NOT claim-level factual grounding."""
    if not answerable:
        return None
    if not cited_page_ids:
        return 0.0
    return len(set(cited_page_ids) & set(relevant_pages)) / len(set(cited_page_ids))
