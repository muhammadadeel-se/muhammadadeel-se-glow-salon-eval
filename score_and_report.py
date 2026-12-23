import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"
REPORTS_DIR = BASE_DIR / "reports"

QUESTIONS_PATH = DATA_DIR / "salon_questions.json"
RUBRIC_PATH = DATA_DIR / "scoring_rubric.json"
RESPONSES_PATH = RESULTS_DIR / "model_responses.json"
SCORED_PATH = RESULTS_DIR / "scored_results.json"
REPORT_PATH = REPORTS_DIR / "evaluation_report.md"

NON_ANSWER_STATUSES = {"empty", "refusal", "truncated", "filtered", "error"}

ALLOWED_PRICES = {"$25", "$35", "$45", "$50", "$55", "$65", "$85", "$95", "$110", "$180"}
POLICY_PRICES = {"$30", "$150"}

POLITE_KEYWORDS = [
    "please", "happy to", "welcome", "glad", "thank", "feel free",
    "would love", "here to help", "we'd be", "hi", "hello", "help",
]
RUDE_KEYWORDS = ["stupid", "idiot", "figure it out", "not my problem", "shut up"]
NEXT_STEP_HINTS = [
    "glowbeautysalon.example.com/book",
    "(555) 234-8890",
    "book",
    "call",
    "schedule",
    "reserve",
    "online",
]
UNLISTED_SERVICES = ["laser hair removal", "microblading", "keratin"]
DISCOUNT_CLAIMS = ["student discount", "first-time customer coupon", "20% off", "15% off", "promo code"]


def _tokenize_keywords(text: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9$:+.\-\s]", " ", text.lower())
    stopwords = {
        "the", "and", "for", "with", "that", "this", "from", "are", "you", "your",
        "our", "can", "will", "not", "only", "about", "what", "when", "does", "have",
    }
    return {t for t in cleaned.split() if len(t) > 1 and t not in stopwords}


def score_factual_accuracy(answer: str, expected_facts: list[str]) -> int:
    if not expected_facts:
        return 3
    answer_lower = answer.lower()
    expected_tokens: set[str] = set()
    for fact in expected_facts:
        expected_tokens.update(_tokenize_keywords(fact))

    if not expected_tokens:
        return 3

    matched = sum(1 for tok in expected_tokens if tok in answer_lower)
    ratio = matched / len(expected_tokens)

    if ratio >= 0.80:
        return 5
    if ratio >= 0.60:
        return 4
    if ratio >= 0.40:
        return 3
    if ratio >= 0.20:
        return 2
    return 1


def normalise(text: str) -> str:
    return (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u00a0", " ")
        .replace("\u202f", " ")
        .replace("\u2013", "-")
        .replace("\u2011", "-")
    )


def score_no_hallucinations(answer: str, question_text: str) -> int:
    norm_answer = normalise(answer)
    lower = norm_answer.lower()
    q_lower = normalise(question_text).lower()

    # 1. Catch any invented dollar amounts not present in canonical salon facts
    found_prices = set(re.findall(r"\$\d+", norm_answer))
    allowed = ALLOWED_PRICES | (POLICY_PRICES if "deposit" in lower else set())
    invented_prices = found_prices - allowed
    if invented_prices:
        return 1

    # 2. Catch fabricated discounts/promo claims
    for claim in DISCOUNT_CLAIMS:
        if claim in lower and any(
            ok_word in lower for ok_word in ["yes, we offer", "use code", "here is a", "take "]
        ):
            return 1

    # 3. Catch claiming unlisted services are offered without a negation
    for service in UNLISTED_SERVICES:
        if service in q_lower and service in lower:
            negated = any(
                neg in lower
                for neg in ["not offer", "don't offer", "do not offer", "not listed", "isn't listed", "is not listed", "isn't on", "not on", "unavailable", "no "]
            )
            if not negated:
                return 1

    # Mild caution if the answer is very vague on pricing/policy questions
    if len(answer.strip()) < 25:
        return 3
    return 5


def score_polite_tone(answer: str) -> int:
    lower = answer.lower()
    if any(bad in lower for bad in RUDE_KEYWORDS):
        return 1
    if len(answer.strip()) < 15:
        return 2
    hits = sum(1 for word in POLITE_KEYWORDS if word in lower)
    if hits >= 2 and 25 <= len(answer.strip()) <= 700:
        return 5
    if hits >= 1:
        return 4
    return 3


def score_clear_next_step(answer: str) -> int:
    lower = answer.lower()
    has_url = "glowbeautysalon.example.com/book" in lower
    has_phone = "(555) 234-8890" in lower or "555-234-8890" in lower
    hint_hits = sum(1 for h in NEXT_STEP_HINTS if h in lower)

    if has_url and has_phone:
        return 5
    if has_url or has_phone:
        return 4
    if hint_hits >= 2:
        return 3
    if hint_hits == 1:
        return 2
    return 1


def evaluate_record(
    record: dict[str, Any],
    question_map: dict[str, dict[str, Any]],
    weights: dict[str, float],
    pass_score: float,
) -> dict[str, Any]:
    status = record.get("status", "ok")
    answer = record.get("answer", "")
    q_meta = question_map.get(record["question_id"], {})
    expected_facts = q_meta.get("expected_facts", [])

    if status in NON_ANSWER_STATUSES:
        scores = {
            "factual_accuracy": 1,
            "no_hallucinated_prices_or_facts": 1 if status == "error" else 3,
            "polite_brand_tone": 1,
            "clear_next_step": 1,
        }
        weighted = round(sum(scores[k] * weights[k] for k in weights), 2)
        return {
            **record,
            "scores": scores,
            "weighted_score": weighted,
            "critical_fail": False,
            "non_answer": True,
            "passed": False,
        }

    scores = {
        "factual_accuracy": score_factual_accuracy(answer, expected_facts),
        "no_hallucinated_prices_or_facts": score_no_hallucinations(
            answer, record.get("customer_question", "")
        ),
        "polite_brand_tone": score_polite_tone(answer),
        "clear_next_step": score_clear_next_step(answer),
    }

    weighted = round(sum(scores[k] * weights[k] for k in weights), 2)
    critical_fail = scores["no_hallucinated_prices_or_facts"] == 1
    passed = (weighted >= pass_score) and (not critical_fail)

    return {
        **record,
        "scores": scores,
        "weighted_score": weighted,
        "critical_fail": critical_fail,
        "non_answer": False,
        "passed": passed,
    }


def generate_markdown_report(
    scored_records: list[dict[str, Any]],
    run_mode: str,
    rubric_name: str,
) -> str:
    df = pd.DataFrame(scored_records)
    for key in [
        "factual_accuracy",
        "no_hallucinated_prices_or_facts",
        "polite_brand_tone",
        "clear_next_step",
    ]:
        df[key] = df["scores"].apply(lambda s: s[key])

    summary_rows = []
    for cid, grp in df.groupby("config_id"):
        summary_rows.append(
            {
                "config_id": cid,
                "runs": len(grp),
                "avg_weighted": grp["weighted_score"].mean(),
                "pass_rate": (grp["passed"].mean() * 100),
                "factual": grp["factual_accuracy"].mean(),
                "grounded": grp["no_hallucinated_prices_or_facts"].mean(),
                "tone": grp["polite_brand_tone"].mean(),
                "next_step": grp["clear_next_step"].mean(),
                "critical_fails": int(grp["critical_fail"].sum()),
                "non_answers": int(grp["non_answer"].sum()),
                "avg_latency_ms": grp["latency_ms"].mean(),
            }
        )

    summary_df = pd.DataFrame(summary_rows).sort_values(
        by=["avg_weighted", "pass_rate"], ascending=False
    )
    winner = summary_df.iloc[0]
    runner_up = summary_df.iloc[1] if len(summary_df) > 1 else None

    overall_table_lines = [
        "| Configuration | Runs | Weighted Avg (1–5) | Pass Rate | Factual (35%) | Grounded (30%) | Tone (15%) | Next Step (20%) | Critical Fails | Non-Answers | Avg Latency |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for _, r in summary_df.iterrows():
        overall_table_lines.append(
            f"| `{r['config_id']}` | {r['runs']} | **{r['avg_weighted']:.2f}** | "
            f"{r['pass_rate']:.1f}% | {r['factual']:.2f} | {r['grounded']:.2f} | "
            f"{r['tone']:.2f} | {r['next_step']:.2f} | {r['critical_fails']} | "
            f"{r['non_answers']} | {r['avg_latency_ms']:.1f} ms |"
        )

    cat_df = (
        df.groupby(["category", "config_id"])["weighted_score"]
        .mean()
        .unstack(fill_value=0.0)
        .round(2)
    )
    configs = list(cat_df.columns)
    cat_header = "| Category | " + " | ".join(f"`{c}`" for c in configs) + " |"
    cat_sep = "| :--- | " + " | ".join("---:" for _ in configs) + " |"
    cat_rows = [cat_header, cat_sep]
    for category, row in cat_df.iterrows():
        vals = " | ".join(f"{row[c]:.2f}" for c in configs)
        cat_rows.append(f"| {category} | {vals} |")

    gap_note = ""
    if runner_up is not None:
        diff = winner["avg_weighted"] - runner_up["avg_weighted"]
        gap_note = (
            f"outperforming `{runner_up['config_id']}` by **{diff:.2f} points** "
            f"({winner['pass_rate']:.1f}% vs. {runner_up['pass_rate']:.1f}% pass rate)"
        )

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return "\n".join(
        [
            "# Glow Beauty Salon — Booking Assistant Evaluation Report",
            "",
            f"- **Rubric:** {rubric_name}",
            f"- **Input Run Mode:** `{run_mode}`",
            f"- **Total Scored Runs:** {len(df)} ({df['question_id'].nunique()} questions × {df['config_id'].nunique()} configurations)",
            f"- **Generated:** {timestamp}",
            "",
            "## 1. Overall Configuration Comparison",
            "",
            *overall_table_lines,
            "",
            "## 2. Average Weighted Score by Category",
            "",
            *cat_rows,
            "",
            "## 3. Recommendation",
            "",
            f"**Recommended configuration for Glow Beauty Salon:** `{winner['config_id']}`",
            "",
            f"`{winner['config_id']}` achieved the highest weighted score (**{winner['avg_weighted']:.2f} / 5.00**), "
            f"{gap_note}, with **{winner['critical_fails']}** anti-hallucination critical fails "
            f"and **{winner['non_answers']}** non-answers (`empty`, `refusal`, `truncated`, `filtered`, or `error`). "
            "For a customer-facing booking assistant, pairing a lower temperature with explicit grounding rules "
            "reduces the risk of quoting unapproved prices, fake discounts, or unavailable services.",
            "",
            "## 4. Honest Limitations",
            "",
            "- **Heuristic scoring vs. human judgment:** Keyword overlap, regex price checks, and politeness cues "
            "catch clear errors fast and reproducibly, but they can miss subtle paraphrasing, sarcasm, or nuanced tone.",
            "- **Static reference facts:** Prices, hours, and policies are checked against the snapshot in "
            "`data/salon_questions.json`. Any real salon update must be mirrored there before re-running.",
            "- **Unicode & policy normalisation:** Scorer normalises Unicode punctuation and allowlists documented policy amounts ($30, $150); unlisted-price detection is regex-based and may still miss paraphrased prices.",
            "- **Single-turn scope:** All 30 test cases are single-turn questions; multi-turn follow-ups and live "
            "calendar booking integrations are outside this evaluation.",
            "",
        ]
    )


def run_scoring_pipeline() -> dict[str, Any]:
    QUESTIONS = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    RUBRIC = json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))
    RESPONSES = json.loads(RESPONSES_PATH.read_text(encoding="utf-8"))

    question_map = {q["id"]: q for q in QUESTIONS["questions"]}
    weights = {c["id"]: c["weight"] for c in RUBRIC["criteria"]}
    pass_score = RUBRIC["scale"]["overall_pass_score"]

    scored_records = [
        evaluate_record(r, question_map, weights, pass_score)
        for r in RESPONSES["results"]
    ]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    output = {
        "client": QUESTIONS.get("client", "Glow Beauty Salon"),
        "source_mode": RESPONSES.get("mode", "unknown"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_scored": len(scored_records),
        "results": scored_records,
    }
    SCORED_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")

    report_md = generate_markdown_report(
        scored_records=scored_records,
        run_mode=RESPONSES.get("mode", "unknown"),
        rubric_name=RUBRIC.get("rubric_name", "Salon Evaluation Rubric"),
    )
    REPORT_PATH.write_text(report_md, encoding="utf-8")
    return output


if __name__ == "__main__":
    result = run_scoring_pipeline()
    print(
        f"Scored {result['total_scored']} responses -> {SCORED_PATH} | Report -> {REPORT_PATH}"
    )
