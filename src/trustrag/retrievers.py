"""Four production retrieval strategies plus a separately labeled offline LSA baseline.

No model is silently replaced with a simpler method if it cannot load.
"""
from __future__ import annotations
import hashlib
import math
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from .schema import Page


def tokens(s: str) -> list[str]:
    return re.findall(r"\w+", s.casefold(), flags=re.UNICODE)


def cosine_scores(matrix: np.ndarray, query: np.ndarray) -> np.ndarray:
    mat = np.asarray(matrix, dtype=np.float32)
    q = np.asarray(query, dtype=np.float32).reshape(-1)
    mat = mat / np.clip(np.linalg.norm(mat, axis=1, keepdims=True), 1e-12, None)
    q = q / max(float(np.linalg.norm(q)), 1e-12)
    return mat @ q


class BM25:
    name = "bm25"

    def __init__(self, pages: list[Page], k1: float = 1.5, b: float = 0.75):
        self.pages, self.k1, self.b = pages, k1, b
        self.docs = [tokens(p.text) for p in pages]
        self.freq = [Counter(doc) for doc in self.docs]
        self.N = len(self.docs)
        self.avgdl = (sum(map(len, self.docs)) / self.N) if self.N else 1.0
        df = Counter(token for doc in self.docs for token in set(doc))
        self.idf = {term: math.log(1 + (self.N - count + 0.5) / (count + 0.5))
                    for term, count in df.items()}

    def score(self, query: str) -> np.ndarray:
        q_terms = set(tokens(query))
        scores = []
        for doc, counts in zip(self.docs, self.freq):
            denom_len = self.k1 * (1 - self.b + self.b * len(doc) / max(self.avgdl, 1e-9))
            scores.append(sum(self.idf.get(term, 0) * (counts[term] * (self.k1 + 1)) /
                              (counts[term] + denom_len) for term in q_terms if counts[term]))
        return np.array(scores, dtype=np.float32)


class DenseSBERT:
    name = "dense"

    def __init__(self, pages: list[Page], model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError('Neural dense retrieval requires: pip install -e ".[dense]"') from exc
        self.model_name = model_name
        self.encoder = SentenceTransformer(model_name, device="cpu")
        self.embeddings = np.asarray(self.encoder.encode(
            [p.text if p.text.strip() else "[NO EXTRACTABLE TEXT]" for p in pages],
            batch_size=16, show_progress_bar=True, normalize_embeddings=True), dtype=np.float32)

    def score(self, query: str) -> np.ndarray:
        emb = self.encoder.encode([query], normalize_embeddings=True)[0]
        return cosine_scores(self.embeddings, emb)


class LSA:
    """Offline reproducibility baseline. Not a neural sentence embedding model."""
    name = "lsa"

    def __init__(self, pages: list[Page]):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        self.text = self.vectorizer.fit_transform([p.text or "empty" for p in pages])
        dim = min(64, self.text.shape[0] - 1, self.text.shape[1] - 1)
        self.svd = TruncatedSVD(n_components=dim, random_state=42) if dim >= 2 else None
        self.embeddings = self.svd.fit_transform(self.text) if self.svd else self.text.toarray()

    def score(self, query: str) -> np.ndarray:
        vector = self.vectorizer.transform([query])
        q = self.svd.transform(vector)[0] if self.svd else vector.toarray()[0]
        return cosine_scores(self.embeddings, q)


def degrade_image(image, size: int = 280):
    """Explicit image-only ablation: downscale then blur. Never edit source PDFs."""
    from PIL import ImageFilter
    img = image.copy().convert("RGB")
    img.thumbnail((size, size))
    return img.filter(ImageFilter.GaussianBlur(radius=1.8))


class ColQwen2:
    name = "colqwen2"

    def __init__(self, pages: list[Page], model_name: str = "vidore/colqwen2-v1.0",
                 device: str = "auto", max_pages: int = 100, degraded: bool = False,
                 cache_dir: str | Path | None = None):
        if len(pages) > max_pages:
            raise ValueError(f"ColQwen2 limited to {max_pages} pages for memory safety; got {len(pages)}")
        try:
            import torch
            from PIL import Image
            from colpali_engine.models import ColQwen2 as Model, ColQwen2Processor
        except ImportError as exc:
            raise RuntimeError('Visual retrieval requires: pip install -e ".[visual]"') from exc
        self.torch = torch
        self.pages = pages
        self.device = "cuda" if device == "auto" and torch.cuda.is_available() else ("cpu" if device == "auto" else device)
        dtype = torch.float32 if self.device == "cpu" else (torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
        self.processor = ColQwen2Processor.from_pretrained(model_name)
        self.model = Model.from_pretrained(model_name, torch_dtype=dtype).to(self.device).eval()
        self.embeddings = []
        cache = Path(cache_dir) if cache_dir else None
        if cache:
            cache.mkdir(parents=True, exist_ok=True)
        for idx, page in enumerate(pages):
            key = hashlib.sha256((page.image_sha256 + model_name + str(degraded)).encode()).hexdigest()
            p = cache / f"{key}.npy" if cache else None
            if p is not None and p.exists():
                arr = np.load(p, allow_pickle=False).astype(np.float32)
            else:
                with Image.open(page.image_path) as source:
                    image = source.convert("RGB")
                if degraded:
                    image = degrade_image(image)
                batch = self.processor.process_images([image]).to(self.device)
                with torch.inference_mode():
                    arr = self.model(**batch)[0].detach().float().cpu().numpy()
                if p is not None:
                    np.save(p, arr.astype(np.float16), allow_pickle=False)
            if arr.ndim != 2:
                raise ValueError(f"Invalid ColQwen2 embedding for page {page.page_id}: {arr.shape}")
            self.embeddings.append(arr)

    def score(self, query: str) -> np.ndarray:
        torch = self.torch
        batch = self.processor.process_queries([query]).to(self.device)
        with torch.inference_mode():
            q = self.model(**batch)[0].detach().float().cpu()
        q = torch.nn.functional.normalize(q, dim=-1)
        scores = []
        for arr in self.embeddings:
            d = torch.nn.functional.normalize(torch.from_numpy(arr).float(), dim=-1)
            scores.append(float((q @ d.T).max(dim=1).values.sum()))
        return np.asarray(scores, dtype=np.float32)


def rank_score(pages: list[Page], scores: np.ndarray, excluded: set[str] | None = None) -> list[dict]:
    if len(scores) != len(pages):
        raise ValueError("Score/page count mismatch")
    excluded = excluded or set()
    results = [{"page_id": p.page_id, "doc_id": p.doc_id, "page_num": p.page_num,
                "score": float(s), "image_path": p.image_path, "text": p.text}
               for p, s in zip(pages, scores) if p.page_id not in excluded and np.isfinite(s)]
    return sorted(results, key=lambda x: (-x["score"], x["page_id"]))


def rrf_score(rankings: list[list[dict]], k: int = 60) -> dict[str, float]:
    weights = defaultdict(float)
    for ranking in rankings:
        for i, r in enumerate(ranking, start=1):
            weights[r["page_id"]] += 1.0 / (k + i)
    return dict(weights)


class RetrieverSuite:
    def __init__(self, pages: list[Page], systems: list[str], model_name: str,
                 col_model: str, device: str, max_visual_pages: int,
                 degraded_images: bool = False, cache_dir=None):
        self.pages = pages
        self.components: dict[str, object] = {}
        for name in systems:
            needs = {"bm25": ["bm25"], "lsa": ["lsa"], "dense": ["dense"],
                     "colqwen2": ["colqwen2"], "hybrid": ["bm25", "dense"],
                     "hybrid_lsa": ["bm25", "lsa"]}
            if name not in needs:
                raise ValueError(f"Unknown retrieval system: {name}")
            for part in needs[name]:
                if part not in self.components:
                    if part == "bm25": self.components[part] = BM25(pages)
                    elif part == "lsa": self.components[part] = LSA(pages)
                    elif part == "dense": self.components[part] = DenseSBERT(pages, model_name)
                    elif part == "colqwen2": self.components[part] = ColQwen2(
                        pages, col_model, device, max_visual_pages, degraded_images, cache_dir)

    def retrieve(self, system: str, query: str, excluded: set[str] | None = None) -> tuple[list[dict], float]:
        start = time.perf_counter()
        if system in ("hybrid", "hybrid_lsa"):
            pair = ("bm25", "dense") if system == "hybrid" else ("bm25", "lsa")
            parts = [rank_score(self.pages, self.components[p].score(query), excluded) for p in pair]
            scores = rrf_score(parts)
            ordered = sorted(parts[0], key=lambda x: (-scores[x["page_id"]], x["page_id"]))
            for row in ordered:
                row["score"] = scores[row["page_id"]]
        else:
            ordered = rank_score(self.pages, self.components[system].score(query), excluded)
        return ordered, time.perf_counter() - start
