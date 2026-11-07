"""TrustRAG CLI: all commands are explicit and reproducible."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
from .io import read_json, write_json
from .ingest import ingest
from .benchmark import run_benchmark, validate_benchmark
from .charts import export_pdf, create_figures
from .demo import generate


def _systems(value: str) -> list[str]:
    return [s.strip() for s in value.split(",") if s.strip()]


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(prog="trustrag", description="TrustRAG-Bench: reproducible retrieval evaluation")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="Generate 8 fictional PDFs, 65 verified-by-construction questions, and offline benchmark")
    demo.add_argument("--data", default="data")
    demo.add_argument("--output", default="outputs/synthetic_demo")
    demo.add_argument("--generate-only", action="store_true")
    ingest_p = sub.add_parser("ingest", help="Ingest sources in a JSON provenance registry")
    ingest_p.add_argument("--registry", required=True)
    ingest_p.add_argument("--index", default="data/index/real")
    ingest_p.add_argument("--dpi", type=int, default=110)
    ingest_p.add_argument("--allow-failures", action="store_true")
    val = sub.add_parser("validate", help="Validate benchmark labels against ingested page IDs")
    val.add_argument("--benchmark", required=True)
    val.add_argument("--index", required=True)
    run = sub.add_parser("run", help="Run actual selected retrievers on the same questions")
    run.add_argument("--benchmark", required=True)
    run.add_argument("--index", required=True)
    run.add_argument("--output", default="outputs/real_run")
    run.add_argument("--systems", default="bm25,dense,colqwen2,hybrid")
    run.add_argument("--top-k", default="1,3,5")
    run.add_argument("--generator", choices=["none", "evidence_excerpt", "gemini"], default="none")
    run.add_argument("--allow-external-api", action="store_true")
    run.add_argument("--gemini-model", default=os.environ.get("TRUSTRAG_GEMINI_MODEL", "gemini-2.5-flash"))
    run.add_argument("--dense-model", default="sentence-transformers/all-MiniLM-L6-v2")
    run.add_argument("--col-model", default="vidore/colqwen2-v1.0")
    run.add_argument("--device", default="auto")
    run.add_argument("--max-visual-pages", type=int, default=100)
    run.add_argument("--drop-gold-evidence", action="store_true")
    run.add_argument("--degrade-images", action="store_true")
    report = sub.add_parser("report", help="Create results chart and PDF from a finished run")
    report.add_argument("--run", default="outputs/synthetic_demo")
    report.add_argument("--out", default="reports/run_report.pdf")
    status = sub.add_parser("status", help="Inspect local benchmark artifacts")
    status.add_argument("--index", default="data/index/demo")
    status.add_argument("--benchmark", default="data/synthetic_benchmark.json")
    args = parser.parse_args(argv)
    if args.command == "demo":
        root = Path(args.data)
        obj = generate(root / "raw" / "synthetic")
        print("Generated original synthetic fixture:", json.dumps(obj, indent=2))
        if args.generate_only:
            return 0
        index = root / "index" / "demo"
        print("Ingestion:", ingest(obj["source_registry"], index, strict=True))
        result = run_benchmark(obj["benchmark"], index, args.output,
            systems=["bm25", "lsa", "hybrid_lsa"], generator="evidence_excerpt", top_ks=[1, 3, 5])
        print("Synthetic smoke-test output:", json.dumps(result, indent=2))
        export_pdf(args.output, Path(args.output) / "synthetic_run_report.pdf")
        return 0
    if args.command == "ingest":
        result = ingest(args.registry, args.index, dpi=args.dpi, strict=not args.allow_failures)
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "validate":
        print(json.dumps(validate_benchmark(args.benchmark, args.index), indent=2))
        return 0
    if args.command == "run":
        systems = _systems(args.systems)
        result = run_benchmark(args.benchmark, args.index, args.output, systems=systems,
            generator=args.generator, top_ks=[int(k) for k in _systems(args.top_k)],
            drop_gold=args.drop_gold_evidence, degraded_images=args.degrade_images,
            dense_model=args.dense_model, col_model=args.col_model, device=args.device,
            max_visual_pages=args.max_visual_pages, allow_external_api=args.allow_external_api,
            gemini_model=args.gemini_model)
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "report":
        print("Report:", export_pdf(args.run, args.out))
        return 0
    if args.command == "status":
        for p in (Path(args.index) / "index_provenance.json", Path(args.index) / "ingestion_status.json", Path(args.benchmark)):
            print(f"{p}: {'EXISTS' if p.exists() else 'NOT GENERATED'}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
