from upload_validator import validate_uploaded_questions


def test_empty_upload_rejected():
    ok, questions, msg = validate_uploaded_questions(b"   ")
    assert ok is False
    assert questions == []
    assert "empty" in msg.lower()


def test_invalid_json_rejected():
    ok, questions, msg = validate_uploaded_questions(b"{not valid json")
    assert ok is False
    assert "invalid json" in msg.lower()


def test_missing_required_keys_rejected():
    bad = b'[{"id": "Q01", "customer_question": "Hi?"}]'
    ok, questions, msg = validate_uploaded_questions(bad)
    assert ok is False
    assert "expected_facts" in msg


def test_valid_upload_accepted():
    good = b'[{"id": "Q01", "customer_question": "Hours?", "expected_facts": ["9 AM"]}]'
    ok, questions, msg = validate_uploaded_questions(good)
    assert ok is True
    assert len(questions) == 1