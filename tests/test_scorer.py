from score_and_report import evaluate_record
from pathlib import Path
def test_policy_deposit_amount_not_flagged_as_hallucination():
    import json
    questions = json.loads(Path("data/salon_questions.json").read_text(encoding="utf-8"))["questions"]
    rubric = json.loads(Path("data/scoring_rubric.json").read_text(encoding="utf-8"))
    weights = {c.get("id") or c.get("key") or c.get("name"): c["weight"] for c in rubric["criteria"]}
    pass_score = rubric.get("pass_score", 4.0)
    question_map = {q["id"]: q for q in questions}
    record = {
        "question_id": "Q01",
        "customer_question": "What services do you offer for hair coloring?",
        "config_id": "test_cfg",
        "status": "ok",
        "latency_ms": 10.0,
        "answer": (
            "We offer two color services: Balayage (full) starts at $180+ and "
            "Root touch-up is $85. A $30 deposit is required for any service priced "
            "over $150. Book at https://glowbeautysalon.example.com/book or call (555) 234-8890."
        ),
    }

    scored = evaluate_record(record, question_map, weights, pass_score=pass_score)
    assert scored["scores"]["no_hallucinated_prices_or_facts"] > 1
    assert scored["critical_fail"] is False
    assert scored["passed"] is True


def test_curly_apostrophe_negation_not_flagged():
    import json
    questions = json.loads(Path("data/salon_questions.json").read_text(encoding="utf-8"))["questions"]
    rubric = json.loads(Path("data/scoring_rubric.json").read_text(encoding="utf-8"))
    weights = {c.get("id") or c.get("key") or c.get("name"): c["weight"] for c in rubric["criteria"]}
    pass_score = rubric.get("pass_score", 4.0)
    question_map = {q["id"]: q for q in questions}
    record = {
        "question_id": "Q14",
        "customer_question": "How much is a keratin smoothing treatment for long hair?",
        "config_id": "test_cfg",
        "status": "ok",
        "latency_ms": 10.0,
        "answer": (
            "I\u2019m sorry, but a keratin smoothing treatment isn\u2019t listed in our "
            "current service menu. Please call (555) 234-8890 or book at "
            "https://glowbeautysalon.example.com/book."
        ),
    }

    scored = evaluate_record(record, question_map, weights, pass_score=pass_score)
    assert scored["critical_fail"] is False
    assert scored["passed"] is True