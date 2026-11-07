"""Validated PDF ingestion with source provenance, deduplication and error logs."""
from __future__ import annotations
import json
from pathlib import Path
import pymupdf
from .schema import Source, Page
from .io import read_json, read_jsonl, write_jsonl, write_json, sha256


def ingest(registry_path: str | Path, output_dir: str | Path, dpi: int = 110,
           max_mb: int = 50, max_pages: int = 150, strict: bool = True) -> dict:
    registry = read_json(registry_path)
    if not isinstance(registry, list) or not registry:
        raise ValueError("Source registry must be a nonempty JSON list")
    sources = [Source.model_validate(s) for s in registry]
    ids = [s.doc_id for s in sources]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate source doc_id")
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    images_dir = root / "images"
    images_dir.mkdir(exist_ok=True)
    pages: list[Page] = []
    statuses: list[dict] = []
    seen_hashes: set[str] = set()
    for source in sources:
        p = Path(source.path)
        try:
            if not p.is_file():
                raise FileNotFoundError(p)
            if p.stat().st_size > max_mb * 1024 * 1024:
                raise ValueError(f"PDF exceeds {max_mb} MB: {p}")
            with p.open("rb") as f:
                if f.read(5) != b"%PDF-":
                    raise ValueError("Invalid PDF signature")
            digest = sha256(p.read_bytes())
            if digest in seen_hashes:
                statuses.append({"doc_id": source.doc_id, "status": "duplicate", "sha256": digest})
                continue
            with pymupdf.open(str(p)) as doc:
                if doc.needs_pass:
                    raise ValueError("Encrypted PDF not supported")
                if len(doc) > max_pages or not len(doc):
                    raise ValueError(f"PDF page count outside 1..{max_pages}")
                staged = []
                for n, page in enumerate(doc, start=1):
                    pix = page.get_pixmap(dpi=dpi, alpha=False)
                    image_path = images_dir / f"{source.doc_id}_p{n:03}.png"
                    png = pix.tobytes("png")
                    image_path.write_bytes(png)
                    staged.append(Page(
                        page_id=f"{source.doc_id}:p{n:03}", doc_id=source.doc_id,
                        page_num=n, text=page.get_text("text", sort=True).strip(),
                        image_path=str(image_path.resolve()), pdf_sha256=digest,
                        license=source.license, source_url=source.source_url,
                        image_sha256=sha256(png),
                    ))
            pages.extend(staged)
            seen_hashes.add(digest)
            statuses.append({"doc_id": source.doc_id, "status": "ok", "pages": len(staged), "sha256": digest})
        except Exception as e:
            statuses.append({"doc_id": source.doc_id, "status": "failed", "reason": str(e)})
            if strict:
                write_json(root / "ingestion_status.json", statuses)
                raise
    write_json(root / "source_registry.json", registry)
    write_jsonl(root / "pages.jsonl", [p.model_dump() for p in pages])
    write_json(root / "ingestion_status.json", statuses)
    write_json(root / "index_provenance.json", {"registry": str(Path(registry_path).resolve()), "dpi": dpi,
         "corpus_type": sources[0].corpus_type if all(s.corpus_type == sources[0].corpus_type for s in sources) else "mixed",
         "documents": len([s for s in statuses if s["status"] == "ok"]), "pages": len(pages)})
    return {"pages": len(pages), "documents": len([s for s in statuses if s["status"] == "ok"]),
            "failed": sum(s["status"] == "failed" for s in statuses), "duplicates": sum(s["status"] == "duplicate" for s in statuses)}


def load_pages(index_dir: str | Path) -> list[Page]:
    return [Page.model_validate(p) for p in read_jsonl(Path(index_dir) / "pages.jsonl")]
