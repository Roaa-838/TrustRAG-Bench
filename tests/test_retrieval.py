import numpy as np
from trustrag.schema import Page
from trustrag.retrievers import BM25, LSA, cosine_scores, rrf_score, rank_score, degrade_image
from PIL import Image


def pages():
    return [Page(page_id=f"x:p{i+1:03}", doc_id="x", page_num=i+1,
                 text=t, image_path="x", pdf_sha256="x", license="demo", image_sha256="x")
            for i,t in enumerate(["apples and grapes", "buses and trains", "birds and insects", "traffic signals"])]


def test_bm25_ranks_target():
    ps = pages()
    rank = rank_score(ps, BM25(ps).score("traffic signals"))
    assert rank[0]["page_id"] == "x:p004"


def test_exclusion():
    ps = pages()
    rank = rank_score(ps, BM25(ps).score("traffic"), excluded={"x:p004"})
    assert all(r["page_id"] != "x:p004" for r in rank)


def test_lsa_returns_scores():
    ps = pages()
    assert len(LSA(ps).score("train travel")) == 4


def test_cosine():
    scores = cosine_scores(np.array([[1,0], [0,1]]), np.array([1,0]))
    assert np.allclose(scores, [1,0])


def test_rrf_prefers_shared():
    a = [{"page_id":"a"},{"page_id":"b"}]
    b = [{"page_id":"b"},{"page_id":"c"}]
    scores = rrf_score([a,b])
    assert scores["b"] > scores["a"]


def test_degrade_does_not_modify_source():
    img = Image.new("RGB", (600,600), "white")
    other = degrade_image(img)
    assert other.size[0] <= 280 and img.size == (600,600)
