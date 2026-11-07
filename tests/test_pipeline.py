import json
from pathlib import Path
import pytest
from trustrag.demo import generate
from trustrag.ingest import ingest, load_pages
from trustrag.benchmark import validate_benchmark, run_benchmark
from trustrag.io import read_json
from trustrag.generation import cited_ids, GeminiGenerator

@pytest.fixture(scope="module")
def fixture_data(tmp_path_factory):
    p = tmp_path_factory.mktemp("trustrag")
    files = generate(p / "data" / "raw")
    assert files["questions"] == 65 and files["documents"] == 8
    result = ingest(files["source_registry"], p / "index", dpi=72)
    return files, p, result


def test_ingestion_counts(fixture_data):
    _, p, result = fixture_data
    assert result["documents"] == 8
    assert result["pages"] == 24
    assert len(load_pages(p / "index")) == 24


def test_question_distribution(fixture_data):
    files, p, _ = fixture_data
    check = validate_benchmark(files["benchmark"], p / "index")
    assert check["categories"] == {"text":15, "table":15, "figure":15, "multi_section":10, "unanswerable":10}


def test_end_to_end_bm25(fixture_data):
    files, p, _ = fixture_data
    r = run_benchmark(files["benchmark"], p / "index", p / "results",
                      systems=["bm25", "lsa", "hybrid_lsa"], generator="evidence_excerpt", top_ks=[1,3,5])
    assert r["rows"] == 65*3*3
    summary = read_json(p / "results" / "summary.json")
    assert "SYNTHETIC" in summary["metadata"]["data_status"]
    assert summary["metadata"]["generator"] == "evidence_excerpt"
    assert all(a["exact_match"] is None for a in summary["aggregates"])


def test_evidence_dropout_is_not_scored_as_regular_retrieval(fixture_data):
    files, p, _ = fixture_data
    run_benchmark(files["benchmark"], p / "index", p / "dropout",
        systems=["bm25"], generator="none", top_ks=[3], drop_gold=True)
    r = read_json(p / "dropout" / "per_question.json")
    assert all(x["recall_at_5"] is None for x in r)
    assert all(not(set(x["retrieved_page_ids"]) & set(x["gold_page_ids"])) for x in r)


def test_duplicate_pdf_detection(fixture_data):
    files, p, _ = fixture_data
    registry = read_json(files["source_registry"])
    registry.append({**registry[0], "doc_id":"other_id"})
    (p / "dupe_registry.json").write_text(json.dumps(registry))
    result = ingest(p / "dupe_registry.json", p / "dupes", dpi=72)
    assert result["duplicates"] == 1


def test_bad_pdf_fails(tmp_path):
    f = tmp_path / "bad.pdf"
    f.write_text("not a pdf")
    registry = tmp_path / "sources.json"
    registry.write_text(json.dumps([{"doc_id":"bad", "path":str(f), "title":"bad",
                                      "license":"test", "permission":"test"}]))
    with pytest.raises(ValueError, match="Invalid PDF signature"):
        ingest(registry, tmp_path / "index")


def test_citation_regex():
    assert cited_ids("Source [demo_01:p003] and [demo_02:p001].") == ["demo_01:p003", "demo_02:p001"]


def test_external_api_guard():
    with pytest.raises(ValueError, match="explicit"):
        GeminiGenerator("gemini-test", False, True)
