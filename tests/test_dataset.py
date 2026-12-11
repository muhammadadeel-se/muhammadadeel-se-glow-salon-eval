import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_questions_schema_and_count():
    payload = json.loads((DATA_DIR / "salon_questions.json").read_text(encoding="utf-8"))
    questions = payload["questions"]

    assert len(questions) >= 30, f"Expected at least 30 questions, found {len(questions)}"

    ids = [q["id"] for q in questions]
    assert len(ids) == len(set(ids)), "Duplicate question IDs detected"

    categories = {q["category"] for q in questions}
    assert categories == {"services", "prices", "hours", "booking"}

    for q in questions:
        assert q["customer_question"].strip()
        assert len(q["expected_facts"]) >= 1
        assert q["expected_next_step"].strip()


def test_rubric_weights_and_levels():
    rubric = json.loads((DATA_DIR / "scoring_rubric.json").read_text(encoding="utf-8"))
    criteria = rubric["criteria"]

    assert 3 <= len(criteria) <= 4
    total_weight = round(sum(c["weight"] for c in criteria), 4)
    assert total_weight == 1.0, f"Criterion weights must sum to 1.0, got {total_weight}"

    for c in criteria:
        assert set(c["levels"].keys()) == {"1", "2", "3", "4", "5"}