import json
from pathlib import Path

import pandas as pd
import streamlit as st

from score_and_report import (
    REPORT_PATH,
    SCORED_PATH,
    evaluate_record,
    run_scoring_pipeline,
)
from upload_validator import validate_uploaded_questions

RESPONSES_PATH = Path("results/model_responses.json")
RUBRIC_PATH = Path("data/scoring_rubric.json")

st.set_page_config(page_title="Glow Beauty Salon ? LLM Eval", layout="wide")

st.title("Glow Beauty Salon ? AI Booking Assistant Evaluation")
st.markdown(
    "**How to read this report:** Responses are scored on a **1?5 weighted scale** "
    "(35% factual accuracy, 30% grounding / no hallucinations, 20% clear next step, 15% tone). "
    "A **4.0+** weighted score with **0 critical fails** is considered ready for customer use."
)

st.sidebar.header("1. Question Set")
source = st.sidebar.radio(
    "Choose input questions:",
    ["Use default salon_questions.json", "Upload custom JSON file"],
)

validated_questions = None
is_custom_upload = False

if source == "Use default salon_questions.json":
    default_path = Path("data/salon_questions.json")
    if default_path.exists():
        raw = json.loads(default_path.read_text(encoding="utf-8"))
        validated_questions = raw.get("questions", raw)
        st.sidebar.success(f"Loaded {len(validated_questions)} default questions.")
    else:
        st.sidebar.error("Default file data/salon_questions.json not found.")
else:
    is_custom_upload = True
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
    elif not is_custom_upload:
        with st.spinner("Scoring default 30 questions and generating report..."):
            try:
                result = run_scoring_pipeline()
                st.success(f"Done! Scored {result['total_scored']} responses.")
            except Exception as exc:
                st.error(f"Could not complete evaluation: {exc}")
    else:
        with st.spinner("Scoring uploaded questions against saved responses..."):
            try:
                rubric = json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))
                weights = {
                    c.get("id") or c.get("key") or c.get("name"): c["weight"]
                    for c in rubric["criteria"]
                }
                pass_score = rubric.get("pass_score", 4.0)
                question_map = {q["id"]: q for q in validated_questions}

                raw_responses = json.loads(RESPONSES_PATH.read_text(encoding="utf-8"))
                responses = (
                    raw_responses
                    if isinstance(raw_responses, list)
                    else raw_responses.get("responses", raw_responses.get("results", []))
                )

                matched = [r for r in responses if r.get("question_id") in question_map]
                unmatched_ids = sorted(
                    set(question_map.keys()) - {r.get("question_id") for r in matched}
                )

                if not matched:
                    st.warning(
                        "None of the uploaded question IDs match the saved model responses in "
                        "`results/model_responses.json`. No live API calls are made from this demo."
                    )
                else:
                    scored_rows = [
                        evaluate_record(r, question_map, weights, pass_score=pass_score)
                        for r in matched
                    ]
                    df_custom = pd.DataFrame(scored_rows)
                    st.success(
                        f"Scored {len(scored_rows)} matching response(s) using your uploaded "
                        f"question file's `expected_facts`."
                    )
                    if unmatched_ids:
                        st.info(
                            f"No saved response found for {len(unmatched_ids)} uploaded ID(s): "
                            f"{', '.join(unmatched_ids)}"
                        )
                    display_cols = [
                        c for c in [
                            "config_id", "question_id", "weighted_score",
                            "critical_fail", "passed", "latency_ms",
                        ]
                        if c in df_custom.columns
                    ]
                    st.subheader("Custom Upload Scored Results")
                    st.dataframe(df_custom[display_cols], use_container_width=True)
            except Exception as exc:
                st.error(f"Could not score uploaded questions: {exc}")

if not is_custom_upload:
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
                c for c in [
                    "config_id", "question_id", "category",
                    "weighted_score", "critical_fail", "passed", "latency_ms",
                ]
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
