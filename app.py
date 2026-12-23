import json
from pathlib import Path

import pandas as pd
import streamlit as st

from score_and_report import REPORT_PATH, SCORED_PATH, run_scoring_pipeline
from upload_validator import validate_uploaded_questions

st.set_page_config(page_title="Glow Beauty Salon — LLM Eval", layout="wide")

st.title("Glow Beauty Salon — AI Booking Assistant Evaluation")
st.markdown(
    "**How to read this report:** Responses are scored on a **1–5 weighted scale** "
    "(35% factual accuracy, 30% grounding / no hallucinations, 20% clear next step, 15% tone). "
    "A **4.0+** weighted score with **0 critical fails** is considered ready for customer use."
)

st.sidebar.header("1. Question Set")
source = st.sidebar.radio(
    "Choose input questions:",
    ["Use default salon_questions.json", "Upload custom JSON file"],
)

validated_questions = None

if source == "Use default salon_questions.json":
    default_path = Path("data/salon_questions.json")
    if default_path.exists():
        raw = json.loads(default_path.read_text(encoding="utf-8"))
        validated_questions = raw.get("questions", raw)
        st.sidebar.success(f"Loaded {len(validated_questions)} default questions.")
    else:
        st.sidebar.error("Default file data/salon_questions.json not found.")
else:
    uploaded = st.sidebar.file_uploader("Upload a questions .json file", type=["json"])
    if uploaded is not None:
        ok, questions, msg = validate_uploaded_questions(uploaded.read())
        if ok:
            st.sidebar.success(msg)
            validated_questions = questions
        else:
            st.sidebar.error(msg)
            st.error(f"Upload error: {msg}")
    else:
        st.sidebar.info("Upload a UTF-8 JSON file with id, customer_question, and expected_facts.")

st.header("2. Run Scoring & View Report")
if st.button("Run Evaluation & Generate Report", type="primary"):
    if validated_questions is None:
        st.warning("Please select a valid question file before running.")
    else:
        with st.spinner("Scoring responses and generating report..."):
            try:
                result = run_scoring_pipeline()
                st.success(f"Done! Scored {result['total_scored']} responses.")
            except Exception as exc:
                st.error(f"Could not complete evaluation: {exc}")

if SCORED_PATH.exists():
    scored_data = json.loads(SCORED_PATH.read_text(encoding="utf-8"))
    rows = (
        scored_data
        if isinstance(scored_data, list)
        else scored_data.get("results") or scored_data.get("scored_results") or []
    )
    if rows:
        df = pd.DataFrame(rows)
        display_cols = [
            c for c in ["config_id", "question_id", "category", "weighted_score", "critical_fail", "passed", "latency_ms"]
            if c in df.columns
        ]
        st.subheader("Scored Results Preview")
        st.dataframe(df[display_cols], use_container_width=True)

if REPORT_PATH.exists():
    st.subheader("Generated Evaluation Report")
    report_md = REPORT_PATH.read_text(encoding="utf-8")
    st.markdown(report_md)
    st.download_button(
        label="Download evaluation_report.md",
        data=report_md,
        file_name="evaluation_report.md",
        mime="text/markdown",
    )