"""Read-only Streamlit dashboard for local result artifacts."""
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="TrustRAG-Bench", layout="wide")
st.title("TrustRAG-Bench | Evidence Retrieval Lab")
st.caption("Research benchmark results. Synthetic fixtures are not empirical research findings.")
run_dir = Path(st.text_input("Local results folder", "outputs/synthetic_demo"))
summary = run_dir / "summary.csv"
if not summary.exists():
    st.info("Run `trustrag demo` or `trustrag run` first. No results found.")
    st.stop()
metadata_path = run_dir / "summary.json"
if metadata_path.exists():
    import json
    meta = json.loads(metadata_path.read_text(encoding="utf-8"))["metadata"]
    if "SYNTHETIC" in meta.get("data_status", ""):
        st.warning("SYNTHETIC SMOKE TEST. These numbers must not be used as research claims.")
    st.write({k: meta.get(k) for k in ["generator", "data_status", "n_pages", "drop_gold", "degraded_images", "grounding_status"]})
df = pd.read_csv(summary)
categories = ["all"] + sorted(x for x in df.category.dropna().unique() if x != "all")
category = st.selectbox("Question category", categories)
top_k = st.select_slider("Top-k", options=sorted(df.top_k.unique()), value=max(df.top_k.unique()))
subset = df[(df.category == category) & (df.top_k == top_k)]
st.dataframe(subset, hide_index=True, use_container_width=True)
cols = st.columns(2)
with cols[0]:
    if "recall_at_5" in subset:
        st.bar_chart(subset.set_index("system")[["recall_at_5", "mrr"]])
with cols[1]:
    if "abstention_accuracy" in subset and subset.abstention_accuracy.notna().any():
        st.bar_chart(subset.set_index("system")["abstention_accuracy"])
st.subheader("Failure case inspector")
per_question = run_dir / "per_question.json"
if per_question.exists():
    questions = pd.read_json(per_question)
    if len(questions):
        key = st.selectbox("Question ID", sorted(questions.question_id.unique()))
        st.dataframe(questions[questions.question_id == key][[
            "system", "top_k", "question_type", "question", "prediction", "retrieved_page_ids", "gold_page_ids"
        ]], use_container_width=True, hide_index=True)
st.caption("Citation-page agreement is not claim-level grounding. Manual evidence review remains necessary.")
