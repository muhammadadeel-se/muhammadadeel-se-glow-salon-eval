from score_and_report import (
    REPORT_PATH,
    SCORED_PATH,
    evaluate_record,
    run_scoring_pipeline,
)


def test_critical_fail_overrides_high_score():
    question_map = {
        "Q08": {
            "id": "Q08",
            "expected_facts": ["$55"],
        }
    }
    weights = {
        "factual_accuracy": 0.35,
        "no_hallucinated_prices_or_facts": 0.30,
        "polite_brand_tone": 0.15,
        "clear_next_step": 0.20,
    }
    record = {
        "question_id": "Q08",
        "customer_question": "How much is a standard women's haircut?",
        "config_id": "test_cfg",
        "status": "ok",
        "latency_ms": 10.0,
        "answer": (
            "Hello! We would be happy to help. A women's haircut is $55, or our special "
            "VIP package is $999! Please call (555) 234-8890 or book at "
            "https://glowbeautysalon.example.com/book."
        ),
    }

    scored = evaluate_record(record, question_map, weights, pass_score=4.0)
    assert scored["scores"]["no_hallucinated_prices_or_facts"] == 1
    assert scored["critical_fail"] is True
    assert scored["passed"] is False


def test_scoring_pipeline_generates_report():
    output = run_scoring_pipeline()
    assert output["total_scored"] >= 60
    assert SCORED_PATH.exists()
    assert REPORT_PATH.exists()

    report_text = REPORT_PATH.read_text(encoding="utf-8")
    assert "## 1. Overall Configuration Comparison" in report_text
    assert "## 3. Recommendation" in report_text
    assert "## 4. Honest Limitations" in report_text