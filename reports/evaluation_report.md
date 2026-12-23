# Glow Beauty Salon — Booking Assistant Evaluation Report

- **Rubric:** Glow Beauty Salon Assistant Evaluation Rubric
- **Input Run Mode:** `mock`
- **Total Scored Runs:** 60 (30 questions × 2 configurations)
- **Generated:** 2026-12-23 15:08 UTC

## 1. Overall Configuration Comparison

| Configuration | Runs | Weighted Avg (1–5) | Pass Rate | Factual (35%) | Grounded (30%) | Tone (15%) | Next Step (20%) | Critical Fails | Non-Answers | Avg Latency |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `config_a_strict_grounded` | 30 | **4.32** | 96.7% | 5.00 | 5.00 | 3.00 | 3.10 | 0 | 0 | 0.1 ms |
| `config_b_conversational` | 30 | **4.26** | 100.0% | 5.00 | 5.00 | 5.00 | 1.30 | 0 | 0 | 0.1 ms |

## 2. Average Weighted Score by Category

| Category | `config_a_strict_grounded` | `config_b_conversational` |
| :--- | ---: | ---: |
| booking | 4.48 | 4.38 |
| hours | 4.20 | 4.23 |
| prices | 4.35 | 4.20 |
| services | 4.19 | 4.20 |

## 3. Recommendation

**Recommended configuration for Glow Beauty Salon:** `config_a_strict_grounded`

`config_a_strict_grounded` achieved the highest weighted score (**4.32 / 5.00**), outperforming `config_b_conversational` by **0.06 points** (96.7% vs. 100.0% pass rate), with **0** anti-hallucination critical fails and **0** non-answers (`empty`, `refusal`, `truncated`, `filtered`, or `error`). For a customer-facing booking assistant, pairing a lower temperature with explicit grounding rules reduces the risk of quoting unapproved prices, fake discounts, or unavailable services.

## 4. Honest Limitations

- **Heuristic scoring vs. human judgment:** Keyword overlap, regex price checks, and politeness cues catch clear errors fast and reproducibly, but they can miss subtle paraphrasing, sarcasm, or nuanced tone.
- **Static reference facts:** Prices, hours, and policies are checked against the snapshot in `data/salon_questions.json`. Any real salon update must be mirrored there before re-running.
- **Unicode & policy normalisation:** Scorer normalises Unicode punctuation and allowlists documented policy amounts ($30, $150); unlisted-price detection is regex-based and may still miss paraphrased prices.
- **Single-turn scope:** All 30 test cases are single-turn questions; multi-turn follow-ups and live calendar booking integrations are outside this evaluation.

## Cost & Latency Comparison

*Estimated using Groq reference rate ($0.075 / 1M input, $0.30 / 1M output tokens). All token counts and costs explicitly state their unit and whether they are measured or estimated.*

| Config | Requests (n) | Avg Latency (ms / req, measured) | P95 Latency (ms / req, measured) | Avg Input Tokens (tok / req) | Avg Output Tokens (tok / req) | Est. Cost (USD / req) | Est. Cost (USD / 1,000 req) | Est. Monthly Cost (USD / 10k req) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `config_a_strict_grounded` | 30 | 0.1 ms | 0.1 ms | 14.9 (estimated) | 41.9 (estimated) | $0.000014 | $0.0137 | $0.14 |
| `config_b_conversational` | 30 | 0.1 ms | 0.1 ms | 14.9 (estimated) | 42.4 (estimated) | $0.000014 | $0.0138 | $0.14 |

### Unit & Method Notes
- **Latency:** Measured wall-clock response time per API call in milliseconds (`ms / req`).
- **Tokens:** Average prompt and completion tokens **per single request** (`tok / req`), marked as `measured` when returned by the API or `estimated` (~4 chars/token) otherwise.
- **Cost:** Calculated from average tokens/request using the reference rates above, shown **per request**, **per 1,000 requests**, and projected for **10,000 requests/month**.
- **Fallback count (`config_a_strict_grounded`):** 30/30 records used the `~4 chars/token` heuristic.
- **Fallback count (`config_b_conversational`):** 30/30 records used the `~4 chars/token` heuristic.
