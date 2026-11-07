import math
import pytest
from trustrag.scoring import (normalize, token_f1, is_abstention, retrieval_metrics,
                              answer_metrics, summarize_rows, supported_page_citation_accuracy)


def test_normalization():
    assert normalize("Cairo,  EGYPT!") == "cairo egypt"


def test_token_f1_identical():
    assert token_f1("The blue route", "the blue route") == 1.0


def test_token_f1_partial():
    assert token_f1("green bus", "green metro") == pytest.approx(0.5)


def test_abstention_exact_not_substring():
    assert is_abstention("Not found in the provided pages.")
    assert not is_abstention("Not found in the provided pages. However, I think...")


def test_multi_page_recall():
    stats = retrieval_metrics(["d1:p002", "d1:p003", "d1:p001"], ["d1:p001", "d1:p002"])
    assert stats["recall_at_1"] == 0.5
    assert stats["recall_at_5"] == 1.0
    assert stats["mrr"] == 1.0
    assert 0 < stats["ndcg_at_5"] <= 1


def test_unanswerable_retrieval_unscored():
    assert retrieval_metrics(["a:p001"], [])["mrr"] is None


def test_no_relevant_results():
    assert retrieval_metrics(["b:p001"], ["a:p001"])["mrr"] == 0


def test_answer_metrics():
    assert answer_metrics("Some answer", "some answer", True)["exact_match"] == 1.0


def test_unanswerable_accuracy():
    assert answer_metrics("Not found in the provided pages.", "", False)["correct_abstention"]


def test_page_citations_not_grounding():
    assert supported_page_citation_accuracy(True, ["d:p001", "d:p003"], ["d:p001"]) == 0.5


def test_summarize_rows():
    rows = [{"answerable": True, "mrr": 0.5, "correct_abstention": None},
            {"answerable": False, "mrr": None, "correct_abstention": True}]
    s = summarize_rows(rows)
    assert s["mrr"] == 0.5 and s["abstention_accuracy"] == 1.0
