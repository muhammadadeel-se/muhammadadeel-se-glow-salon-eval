# Glow Beauty Salon — LLM Evaluation Harness

An automated evaluation harness and interactive Streamlit web app for benchmarking AI booking-assistant configurations for **Glow Beauty Salon** on a weighted 1–5 rubric (factual accuracy, grounding / no hallucinations, clear next step, and polite tone).

## Live Web App (Streamlit Cloud)

- **Live Demo:** https://muhammadadeel-se-glow-salon-evalgit-ifyibcapplha8yuctr4rpte.streamlit.app/

### What You Can Do in the App
- Use the default `data/salon_questions.json` (30 questions) or **upload a custom UTF-8 JSON question file**.
- Invalid, empty, non-UTF-8, malformed JSON, or missing-key uploads are caught cleanly by `upload_validator.py` with clear error messages instead of crashing the app.
- Click **Run Evaluation & Generate Report** to execute `score_and_report.py`, inspect the scored results table, view the full rendered `reports/evaluation_report.md`, and download it as Markdown.

## Scoring & Safety Checks

- **Weighted 1–5 Rubric:**
  - **35%** Factual accuracy
  - **30%** Grounding / no hallucinated prices or facts (critical-fail gate)
  - **20%** Clear next step (booking link or phone number)
  - **15%** Polite brand tone
- **Unicode & Policy Normalisation (`score_and_report.py`):**
  - Normalises curly apostrophes (`’` → `'`), quotes, non-breaking spaces, and en-dashes before regex checks so valid negations (e.g., `"isn’t listed"`) are not misclassified.
  - Separates documented deposit policy amounts (`$30`, `$150`) from general service prices so they are only allowed when the response mentions `"deposit"`.

## Project Structure

- `app.py` — Streamlit web interface for running evaluations and viewing/downloading reports.
- `upload_validator.py` — Safe validator for uploaded custom JSON question files.
- `score_and_report.py` — Automated scorer and Markdown report generator.
- `data/salon_questions.json` — Default 30-question salon evaluation dataset.
- `data/scoring_rubric.json` — Scoring criteria, weights, and pass threshold.
- `results/` — Model responses and scored output (`scored_results.json`).
- `reports/evaluation_report.md` — Generated configuration comparison report.
- `tests/` — Pytest suites (`test_scorer.py`, `test_upload_validator.py`, `test_dataset.py`, `test_runner.py`).

## Run Locally

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
## Cost, Latency & Security

- **Security Review:** See [SECURITY_REVIEW.md](SECURITY_REVIEW.md) for documented risks (API key exposure, prompt injection, malformed uploads, hallucinated pricing) and mitigations.
- **Reproduce Cost & Latency Measurements:** Run `python cost_latency_report.py` to read `results/model_responses.json`, print the comparison table with explicit units (`ms / req`, `tok / req`, `USD / req`, `USD / 1,000 req`, `USD / 10k req/month`) and `measured` vs. `estimated` labels, and update the `## Cost & Latency Comparison` section in `reports/evaluation_report.md`.


## Project Links & Handover

- **Client Handover Guide:** [HANDOVER.md](HANDOVER.md)
- **Evaluation Report:** [reports/evaluation_report.md](reports/evaluation_report.md)
- **Security Review:** [SECURITY_REVIEW.md](SECURITY_REVIEW.md)
- **Live Web App:** https://muhammadadeel-se-glow-salon-evalgit-ifyibcapplha8yuctr4rpte.streamlit.app/


- **Demo Recording:** https://drive.google.com/file/d/1o0mt5CyRFQbF6jOx6Guu15-Mpm_DXaS0/view?usp=sharing

