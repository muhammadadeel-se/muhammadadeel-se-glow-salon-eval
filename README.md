## Task 3: Automated Scoring & Comparison Report (`score_and_report.py`)

`score_and_report.py` applies the 4 weighted criteria from `data/scoring_rubric.json` to every saved reply in `results/model_responses.json`, saves per-question scores to `results/scored_results.json`, and uses **Pandas** to generate the client-facing comparison report at `reports/evaluation_report.md`.

### How Scoring Works
- **Factual Accuracy & Completeness (35%):** Keyword/fact overlap against each question's `expected_facts` in `data/salon_questions.json`.
- **No Made-Up Prices or Services (30%):** Regex checks against canonical salon prices (`$25`–`$180`), unlisted services (e.g., laser hair removal, microblading, keratin), and fabricated discounts. Any hallucination scores `1` and triggers `critical_fail = True`, forcing `passed = False` regardless of other criteria.
- **Polite & Welcoming Salon Tone (15%):** Checks welcoming phrasing, conciseness, and absence of rude wording.
- **Clear Actionable Next Step (20%):** Checks for the booking URL (`https://glowbeautysalon.example.com/book`) and/or phone number (`(555) 234-8890`).
- **Non-Answer Handling:** Any reply marked `empty`, `refusal`, `truncated`, `filtered`, or `error` by `run_eval.py` is flagged `non_answer = True` and failed automatically so it never inflates accuracy scores.

### Regenerate the Report & Run Tests (PowerShell)
```powershell
python -m pip install -r requirements.txt
python score_and_report.py
python -m pytest -q