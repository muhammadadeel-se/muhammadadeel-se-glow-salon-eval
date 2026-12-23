# Glow Beauty Salon — Booking Assistant Evaluation Report

- **Rubric:** Glow Beauty Salon Assistant Evaluation Rubric
- **Input Run Mode:** `mock`
- **Total Scored Runs:** 60 (30 questions × 2 configurations)
- **Generated:** 2026-12-23 07:39 UTC

## 1. Overall Configuration Comparison

| Configuration | Runs | Weighted Avg (1–5) | Pass Rate | Factual (35%) | Grounded (30%) | Tone (15%) | Next Step (20%) | Critical Fails | Non-Answers | Avg Latency |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `config_a_strict_grounded` | 30 | **4.16** | 83.3% | 5.00 | 4.47 | 3.00 | 3.10 | 4 | 0 | 0.1 ms |
| `config_b_conversational` | 30 | **4.10** | 86.7% | 5.00 | 4.47 | 5.00 | 1.30 | 4 | 0 | 0.0 ms |

## 2. Average Weighted Score by Category

| Category | `config_a_strict_grounded` | `config_b_conversational` |
| :--- | ---: | ---: |
| booking | 4.21 | 4.11 |
| hours | 4.20 | 4.23 |
| prices | 4.05 | 3.90 |
| services | 4.19 | 4.20 |

## 3. Recommendation

**Recommended configuration for Glow Beauty Salon:** `config_a_strict_grounded`

`config_a_strict_grounded` achieved the highest weighted score (**4.16 / 5.00**), outperforming `config_b_conversational` by **0.06 points** (83.3% vs. 86.7% pass rate), with **4** anti-hallucination critical fails and **0** non-answers (`empty`, `refusal`, `truncated`, `filtered`, or `error`). For a customer-facing booking assistant, pairing a lower temperature with explicit grounding rules reduces the risk of quoting unapproved prices, fake discounts, or unavailable services.

## 4. Honest Limitations

- **Heuristic scoring vs. human judgment:** Keyword overlap, regex price checks, and politeness cues catch clear errors fast and reproducibly, but they can miss subtle paraphrasing, sarcasm, or nuanced tone.
- **Static reference facts:** Prices, hours, and policies are checked against the snapshot in `data/salon_questions.json`. Any real salon update must be mirrored there before re-running.
- **Mock vs. live caveat:** When input data comes from `--mock` mode, scores verify the evaluation pipeline and rubric mechanics—not real LLM behavior. Always regenerate the report after a live Groq run.
- **Single-turn scope:** All 30 test cases are single-turn questions; multi-turn follow-ups and live calendar booking integrations are outside this evaluation.
