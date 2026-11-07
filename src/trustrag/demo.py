"""Generate entirely ORIGINAL fictional reports with known evidence annotations.

This data is synthetic engineering QA. It is deliberately NOT a research dataset.
No external PDFs, scraped documents, or real-world findings are packaged.
"""
from __future__ import annotations
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from .io import write_json

CITIES = [
    ("Harborhaven", "Marina Way"), ("Mapleford", "North Ring"),
    ("Stonebridge", "Market Link"), ("Rivercrest", "Canal Road"),
    ("Pinehaven", "University Loop"), ("Eastmere", "Lake Road"),
    ("Willowfield", "Station Avenue"), ("Brightvale", "Central Route"),
]
MODES = ["Bus", "Metro", "Bicycle"]
AREAS = ["North", "East", "West"]


def _title(c, head: str, sub: str):
    c.setFillColor(HexColor("#12213c"))
    c.rect(0, 760, 595, 82, fill=1, stroke=0)
    c.setFillColor(HexColor("#ffffff"))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(44, 804, head)
    c.setFont("Helvetica", 9)
    c.drawString(45, 783, sub)
    c.setFillColor(HexColor("#10263b"))


def generate(root: str | Path, benchmark_path: str | Path | None = None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    bench_path = Path(benchmark_path) if benchmark_path else root.parent.parent / "synthetic_benchmark.json"
    registry = []
    all_questions = []
    groups = {"text": [], "table": [], "figure": [], "multi_section": [], "unanswerable": []}
    for i, (city, corridor) in enumerate(CITIES):
        docid = f"demo_{i+1:02}"
        t_min = 18 + i * 2
        shuttle = 18 + i * 3
        trips = {"Bus": 33 + i * 4, "Metro": 42 + i * 5, "Bicycle": 11 + i}
        district_scores = {"North": 54 + i, "East": 63 + i * 2, "West": 37 + i}
        leader = max(trips, key=trips.get)
        lead_dist = max(district_scores, key=district_scores.get)
        pdf = root / f"{docid}.pdf"
        image = root / f"{docid}_figure.png"
        fig, ax = plt.subplots(figsize=(6.5, 3.3))
        ax.bar(list(district_scores), list(district_scores.values()))
        ax.set_ylim(0, 100)
        ax.set_ylabel("Green access score / 100")
        for j, score in enumerate(district_scores.values()):
            ax.text(j, score + 1, str(score), ha="center", fontsize=11)
        fig.tight_layout()
        fig.savefig(image, dpi=125)
        plt.close(fig)
        c = canvas.Canvas(str(pdf), pagesize=A4)
        c.setTitle(f"FICTIONAL demonstration city audit - {city}")
        # Page 1 - textual facts
        _title(c, f"{city}: Mobility Review", "FICTIONAL SYNTHETIC AUDIT | 2025 | TEST FIXTURE")
        c.setFont("Helvetica-Bold", 13)
        c.drawString(44, 711, "Executive Summary")
        lines = [
            f"The primary monitored corridor in {city} is {corridor}.",
            f"The 2025 mobility audit recorded a mean corridor travel time of {t_min} minutes.",
            f"Electric shuttle coverage reached {shuttle} percent of the study area's stops.",
            "All numbers and names in this report are fictional and invented for testing.",
            "This document is NOT an official government or scientific report.",
            "Method: synthetic example values created by a deterministic script.",
        ]
        c.setFont("Helvetica", 11)
        for j, line in enumerate(lines):
            c.drawString(44, 678 - j * 26, line)
        c.setFont("Helvetica", 9)
        c.drawString(44, 60, "SYNTHETIC TEST FIXTURE / Do not cite as empirical evidence.")
        c.showPage()
        # Page 2 - actual table with parsable text
        _title(c, f"{city}: Mode Volumes", "FICTIONAL SYNTHETIC AUDIT | TABLE A | THOUSANDS OF ANNUAL TRIPS")
        c.setFont("Helvetica-Bold", 13)
        c.drawString(44, 703, "Table A: Annual passenger trips by mode")
        c.setFont("Helvetica-Bold", 11)
        c.drawString(65, 651, "Mode")
        c.drawString(230, 651, "Trips (thousands)")
        c.drawString(425, 651, "Index")
        for j, mode in enumerate(MODES):
            y = 614 - 48 * j
            c.setFillColor(HexColor("#f2f6fb" if j % 2 == 0 else "#ffffff"))
            c.rect(50, y - 16, 480, 37, fill=1, stroke=0)
            c.setFillColor(HexColor("#172739"))
            c.setFont("Helvetica", 11)
            c.drawString(65, y, mode)
            c.drawString(236, y, str(trips[mode]))
            c.drawString(425, y, str(70 + i + j))
        c.setFont("Helvetica", 9)
        c.drawString(45, 60, "SYNTHETIC TEST FIXTURE / Do not cite as empirical evidence.")
        c.showPage()
        # Page 3 - raster figure, text intentionally not machine-extractable
        _title(c, f"{city}: District Comparison", "FICTIONAL SYNTHETIC AUDIT | FIGURE 1")
        c.setFont("Helvetica-Bold", 13)
        c.drawString(44, 703, "Figure 1: District green access indicator")
        c.drawImage(str(image), 45, 300, width=495, height=260)
        c.setFont("Helvetica", 10)
        c.drawString(45, 263, "This chart is rasterized; values are visible in the figure.")
        c.drawString(45, 60, "SYNTHETIC TEST FIXTURE / Do not cite as empirical evidence.")
        c.showPage()
        c.save()
        registry.append({"doc_id": docid, "path": str(pdf.resolve()),
                         "title": f"Fictional Mobility Review: {city}",
                         "source_url": None, "license": "CC0-1.0 (original synthetic fixture)",
                         "permission": "Entirely original generated test document", "corpus_type": "synthetic",
                         "external_api_policy": "never"})
        def question(cat, qtext, answer, page_nums):
            groups[cat].append({"question_id": "", "question_type": cat, "question": qtext,
                                "reference_answer": answer,
                                "relevant_pages": [{"doc_id": docid, "page_num": p} for p in page_nums],
                                "answerable": bool(page_nums), "source_document": docid,
                                "annotation_method": "programmatic_from_original_synthetic_source"})
        question("text", f"According to {city}'s 2025 audit, how many minutes was the mean corridor travel time?",
                 f"{t_min} minutes", [1])
        if i < 7:
            question("text", f"Which corridor did the {city} 2025 mobility audit monitor?", corridor, [1])
        question("table", f"For {city}, which transport mode has the largest annual trips in Table A?", leader, [2])
        if i < 7:
            question("table", f"How many annual bus trips in thousands does the {city} Table A record?", str(trips["Bus"]), [2])
        question("figure", f"For {city}, which district has the highest green access score in Figure 1?", lead_dist, [3])
        if i < 7:
            question("figure", f"What is {city}'s North district green access score in Figure 1?", str(district_scores["North"]), [3])
        question("multi_section", f"For {city}, name the monitored corridor and the highest-volume mode from Table A.",
                 f"{corridor}; {leader}", [1, 2])
        if i < 2:
            question("multi_section", f"For {city}, give the mean travel time and the highest scoring Figure 1 district.",
                     f"{t_min} minutes; {lead_dist}", [1, 3])
        question("unanswerable", f"What was the official audit cost of the unreported deep-sea tunnel in {city}?",
                 "Not found in the provided pages.", [])
        if i < 2:
            question("unanswerable", f"Which private contractor bought the imaginary floating subway for {city}?",
                     "Not found in the provided pages.", [])
    expected = {"text": 15, "table": 15, "figure": 15, "multi_section": 10, "unanswerable": 10}
    assert {k: len(v) for k, v in groups.items()} == expected
    for category in expected:
        for item in groups[category]:
            item["question_id"] = f"S{len(all_questions)+1:03}"
            all_questions.append(item)
    registry_path = root.parent.parent / "synthetic_sources.json"
    write_json(registry_path, registry)
    write_json(bench_path, {"dataset_name": "TrustRAG original synthetic fixture v1",
                           "corpus_type": "synthetic", "description": "Original fictional PDFs - engineering-only verification; not independent research",
                           "reviewed_by": "Programmatic deterministic annotation (not external human review)",
                           "questions": all_questions})
    return {"documents": len(registry), "questions": len(all_questions),
            "source_registry": str(registry_path), "benchmark": str(bench_path)}
