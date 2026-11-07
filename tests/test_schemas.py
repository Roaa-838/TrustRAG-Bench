import pytest
from pydantic import ValidationError
from trustrag.schema import Benchmark, Question, Source


def test_valid_question():
    q = Question(question_id="Q1", question_type="table", question="What is reported?",
                 reference_answer="yes", relevant_pages=[{"doc_id":"a","page_num":1}], answerable=True)
    assert q.relevant_pages[0].id == "a:p001"


def test_missing_gold_rejected():
    with pytest.raises(ValidationError):
        Question(question_id="Q1", question_type="table", question="What is reported?",
                 reference_answer="yes", relevant_pages=[], answerable=True)


def test_unanswerable_gold_rejected():
    with pytest.raises(ValidationError):
        Question(question_id="Q1", question_type="table", question="What is reported?",
                 reference_answer="", relevant_pages=[{"doc_id":"a","page_num":1}], answerable=False)


def test_duplicate_question_ids_rejected():
    q = {"question_id":"A", "question_type":"text", "question":"Which method was used?",
         "reference_answer":"b", "relevant_pages":[{"doc_id":"a","page_num":1}], "answerable":True}
    with pytest.raises(ValidationError):
        Benchmark(dataset_name="x", description="x", questions=[q,q])


def test_source_id_no_slash():
    with pytest.raises(ValidationError):
        Source(doc_id="../../private", path="x", title="x", license="x", permission="x")
