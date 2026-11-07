"""Create a documentation PDF with NO manufactured empirical results."""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether)

root=Path(__file__).parent
out=root/'reports'/'research_report.pdf'
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='HeroT', parent=styles['Title'], fontName='Helvetica-Bold', fontSize=22, leading=27, textColor=colors.HexColor('#173456'), spaceAfter=8, alignment=TA_LEFT))
styles.add(ParagraphStyle(name='SubT', parent=styles['Normal'], fontSize=11, leading=16, textColor=colors.HexColor('#54718b'), spaceAfter=15))
styles.add(ParagraphStyle(name='HeadT',parent=styles['Heading2'],fontSize=12,leading=16,textColor=colors.HexColor('#145c77'),spaceBefore=13,spaceAfter=7))
styles.add(ParagraphStyle(name='BodyT',parent=styles['BodyText'],fontSize=9.4,leading=14.2,spaceAfter=7))
styles.add(ParagraphStyle(name='SmallT',parent=styles['BodyText'],fontSize=8.2,leading=12,spaceAfter=5))
styles.add(ParagraphStyle(name='NoteT',parent=styles['BodyText'],fontSize=9.2,leading=14,textColor=colors.HexColor('#5e4b2d'),spaceAfter=8))

def P(s, sty='BodyT'):return Paragraph(s,styles[sty])

def tbl(rows, widths=None):
    t=Table([[P(str(c),'SmallT') for c in row] for row in rows],colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7eef4')),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f6f9fc')]),
        ('BOX',(0,0),(-1,-1),.4,colors.HexColor('#cad4dc')),
        ('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#8fb5c3')),
        ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),8),
        ('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),7),
    ]));return t

story=[]
story.append(P('TrustRAG-Bench','HeroT'))
story.append(P('Reproducible evaluation of multimodal retrieval and evidence-grounded reasoning','SubT'))
story.append(P('<b>Research methodology draft - November 2026</b> | Author: Roaa Raafat','BodyT'))
story.append(P('<b>STATUS: FRAMEWORK IMPLEMENTED. NO REAL-WORLD COMPARATIVE FINDINGS ARE CLAIMED.</b> The supplied fictional 8-document, 65-question benchmark is designed for software integration checks, not external model-quality claims.','NoteT'))
story.append(P('1. Research question','HeadT'))
story.append(P('For documents with text, tables and raster charts, how accurately do lexical, neural dense, visual late-interaction and hybrid retrieval methods identify supporting pages? What happens to answer generation and abstention when relevant evidence is missing?'))
story.append(P('2. Experimental systems','HeadT'))
story.append(tbl([
 ['System','Representation','Ranking / purpose'],
 ['A. BM25','Extracted per-page text','Lexical baseline'],
 ['B. SBERT','Sentence-transformer page embeddings','Neural dense semantic baseline'],
 ['C. ColQwen2','Image patch embeddings','Multi-vector MaxSim visual retrieval'],
 ['D. Hybrid','BM25 and SBERT rankings','Reciprocal rank fusion (RRF)'],
 ],[86,180,225]))
story.append(Spacer(1,11))
story.append(P('A separately labeled offline TF-IDF + LSA implementation validates evaluation code without model downloads; it must not be reported as SBERT or ColQwen2.'))
story.append(P('3. Data provenance and integrity','HeadT'))
story.append(P('Real evaluation requires 8-12 PDF documents with verified individual licensing, a registered source URL and SHA256 per PDF, consistent page IDs, 65 independently checked questions, and a review log. Pydantic validates document and annotation records. Duplicate document hashes are detected and invalid/encrypted PDFs rejected.'))
story.append(PageBreak())
story.append(P('Evaluation design','HeroT'))
story.append(P('4. Planned benchmark composition','HeadT'))
story.append(tbl([
 ['Question type','Target count','Evidence annotation'],
 ['Text retrieval','15','One or more cited pages'],
 ['Tables','15','Page of original table'],
 ['Figures / charts','15','Visual evidence page(s)'],
 ['Multi-section reasoning','10','All pages needed'],
 ['Unanswerable','10','Empty gold-page list'],
 ],[165,85,241]))
story.append(Spacer(1,11))
story.append(P('5. Measurements','HeadT'))
story.append(P('<b>Retrieval:</b> Hit@1, Recall@1, Recall@5, MRR, nDCG@5 and retrieval recall at the selected evidence depth. Answerable questions contribute to retrieval metrics; unanswerable ones are measured separately.'))
story.append(P('<b>Answer quality:</b> normalized exact match and token F1 for genuine answer-generator runs; correct abstention on unanswerable questions. A diagnostic evidence excerpt is not a QA model and receives no answer-quality credit.'))
story.append(P('<b>Citations and factuality:</b> cited-page agreement is an automatically measurable evidence-localization proxy. It does <b>not</b> establish that every generated claim is supported. Claim-level grounding is reserved for manual reviewers.'))
story.append(P('<b>Efficiency:</b> retrieval/generation elapsed time, reported alongside hardware/software environment, model IDs and question counts. Token usage may be logged; costs are not guessed.'))
story.append(P('6. Ablations','HeadT'))
story.append(tbl([
 ['Ablation','Control','Interpretation'],
 ['Retrieval depth','Top-1, top-3 and top-5','Does added context help or distract?'],
 ['Missing evidence','Remove all annotated gold pages','Does generator abstain?'],
 ['Image degradation','Downscale/blur pages for ColQwen2','Sensitivity to visual quality'],
 ],[111,158,222]))
story.append(P('Because the missing-evidence condition withholds known relevant pages, its retrieval metrics are marked inapplicable rather than misreported as normal retrieval scores.','SmallT'))
story.append(PageBreak())
story.append(P('Reproducibility and limitations','HeroT'))
story.append(P('7. Executable workflow','HeadT'))
story.append(P('1. Register and ingest properly licensed PDFs. 2. Manually verify questions and source-page labels. 3. Validate benchmark schema and physical PDF page numbering. 4. Run BM25, SBERT, ColQwen2 and RRF with fixed questions. 5. Add a single fixed generator when permitted. 6. Review unsupported claims and citation failures. 7. Repeat ablations. 8. Export aggregate results and disclose any omissions.'))
story.append(P('8. Synthetic integration fixture','HeadT'))
story.append(P('The project generates eight entirely original fictional three-page PDF reports and 65 automatically annotated questions (15 text, 15 tables, 15 figures, 10 multi-section, 10 unanswerable). The fixture tests the pipeline end to end. Its numbers are explicitly synthetic, are not independently manually validated, and must not appear as scholarship research performance claims.'))
story.append(P('9. Risk register','HeadT'))
story.append(tbl([
 ['Risk','Mitigation'],
 ['Unlicensed or restricted content','Verify each source and exclude sensitive PDFs'],
 ['LLM extrapolates from retrieved pages','Evaluate abstention and manual claim support'],
 ['Figure text not extractable','Compare by question type; document visual-only pages'],
 ['Incomplete gold annotations','Human review of sources and all evidence pages'],
 ['Insufficient ColQwen2 GPU memory','Use a small pilot or suitable permitted cloud GPU'],
 ['Model/API version drift','Record version IDs, date and parameters'],
 ],[171,320]))
story.append(Spacer(1,11))
story.append(P('10. Scholarship relevance','HeadT'))
story.append(P('Paris-Saclay DKAI: knowledge, retrieval and evidence grounding. Lille / DEAI / EDISS: data engineering, baseline design and reproducible evaluation. CNAM: deployed AI component benchmarking. EMILDAI: traceability and human oversight. No claim of legal compliance is made.'))
story.append(P('Next milestone','HeadT'))
story.append(P('Create an 8-12-document licensed public benchmark with independently reviewed evidence and run the neural dense and visual model comparisons. Replace this methodology draft with genuine results only after completing the documented protocol.'))

def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor('#dce4ed'))
    canvas.line(45,35,550,35)
    canvas.setFont('Helvetica',8)
    canvas.setFillColor(colors.HexColor('#7890a4'))
    canvas.drawString(45,22,'TrustRAG-Bench | methodology draft - NOT empirical results')
    canvas.drawRightString(550,22,str(doc.page))

SimpleDocTemplate(str(out), pagesize=A4, leftMargin=45, rightMargin=45, topMargin=42, bottomMargin=49, title='TrustRAG-Bench Research Methodology').build(story,onFirstPage=footer,onLaterPages=footer)
print(out)
