"""Figure generation and methodology/aggregate report (never claims clinical or factual grounding)."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.colors import HexColor
from .io import read_json


def create_figures(run_dir: str | Path) -> list[str]:
    run_dir = Path(run_dir)
    obj = read_json(run_dir / "summary.json")
    aggregates = pd.DataFrame(obj["aggregates"])
    figs = []
    if aggregates.empty:
        return figs
    subset = aggregates[(aggregates.category == "all") & (aggregates.top_k == 5)]
    for metric, label in [("recall_at_5", "Recall@5"), ("mrr", "MRR"),
                          ("abstention_accuracy", "Abstention accuracy")]:
        eligible = subset.dropna(subset=[metric])
        if eligible.empty:
            continue
        fig, ax = plt.subplots(figsize=(8.5, 4.5))
        ax.bar(eligible.system.astype(str), eligible[metric].astype(float))
        ax.set_ylabel(label)
        ax.set_ylim(0, 1.05)
        ax.set_title(f"{label} by retrieval method (top-k = 5)")
        fig.tight_layout()
        path = run_dir / f"{metric}_comparison.png"
        fig.savefig(path, dpi=150)
        plt.close(fig)
        figs.append(str(path))
    return figs


def export_pdf(run_dir: str | Path, out_path: str | Path):
    run_dir, out_path = Path(run_dir), Path(out_path)
    obj = read_json(run_dir / "summary.json")
    meta, agg = obj["metadata"], obj["aggregates"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    story = [Paragraph("TrustRAG-Bench | Experimental Run Report", styles["Title"]), Spacer(1, 12)]
    for line in [
        f"Dataset status: {meta['data_status']}",
        f"Generator: {meta['generator']}",
        f"Number of pages: {meta['n_pages']}",
        f"Questions: {meta['provenance']['question_count']}",
        f"Missing-evidence ablation: {meta['drop_gold']}",
        f"Image degradation: {meta['degraded_images']}",
        "Warning: citation page agreement does not establish claim-level factual grounding.",
        "Warning: synthetic demonstration outcomes are engineering checks, not research findings.",
    ]:
        story += [Paragraph(line, styles["BodyText"]), Spacer(1, 6)]
    story += [Spacer(1, 10), Paragraph("Methodology", styles["Heading2"]),
              Paragraph("Each retrieval system receives the same benchmark questions. Retrieval metrics are computed from annotated evidence pages. Answer metrics are only computed for an actual QA generator, not for the evidence-excerpt diagnostic. No manual claim-grounding scores are fabricated. Missing-evidence experiments exclude gold pages before ranking and withhold those scores from normal retrieval benchmarks.", styles["BodyText"]), Spacer(1, 12)]
    subset = [a for a in agg if a["category"] == "all" and a["top_k"] == 5]
    data = [["Method", "Recall@5", "MRR", "Abstention"]]
    def fmt(x): return "N/A" if x is None else f"{x:.3f}"
    for a in subset:
        data.append([a["system"], fmt(a["recall_at_5"]), fmt(a["mrr"]), fmt(a["abstention_accuracy"])])
    if len(data) > 1:
        table = Table(data, repeatRows=1, colWidths=[155, 90, 80, 100])
        table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), HexColor("#e7eef6")),
             ("GRID", (0,0), (-1,-1), 0.3, HexColor("#b7c4d2")),
             ("BOTTOMPADDING",(0,0),(-1,-1),8), ("TOPPADDING",(0,0),(-1,-1),8)]))
        story += [table, Spacer(1, 14)]
    figures = create_figures(run_dir)
    for fig in figures[:2]:
        story += [RLImage(fig, width=450, height=238), Spacer(1, 8)]
    story += [Paragraph("Limitations", styles["Heading2"]),
             Paragraph("Public report pages may contain inaccessible information in rasterized plots. Model outputs and citations need independent verification. This report makes no unverified assertions about improvements, statistical significance, generalization, or publication status.", styles["BodyText"])]
    SimpleDocTemplate(str(out_path), pagesize=__import__("reportlab.lib.pagesizes", fromlist=["A4"]).A4,
        leftMargin=45, rightMargin=45, topMargin=43, bottomMargin=43).build(story)
    return str(out_path)
