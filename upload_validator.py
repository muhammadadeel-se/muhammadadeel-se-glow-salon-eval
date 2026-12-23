import json
from typing import Any

REQUIRED_KEYS = {"id", "customer_question", "expected_facts"}


def validate_uploaded_questions(raw_bytes: bytes) -> tuple[bool, list[dict[str, Any]], str]:
    """Validate an uploaded JSON question file without crashing."""
    if not raw_bytes or not raw_bytes.strip():
        return False, [], "The uploaded file is empty. Please upload a valid JSON file."

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return False, [], "Could not read the file. Please make sure it is saved as UTF-8 JSON."

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return False, [], f"Invalid JSON format at line {exc.lineno}: {exc.msg}."

    # Support either {"questions": [...]} or a top-level list [...]
    if isinstance(data, dict) and "questions" in data:
        questions = data["questions"]
    elif isinstance(data, list):
        questions = data
    else:
        return (
            False,
            [],
            "JSON must be a list of questions or an object containing a 'questions' list.",
        )

    if not isinstance(questions, list) or len(questions) == 0:
        return False, [], "No questions found in the uploaded file."

    for idx, item in enumerate(questions, start=1):
        if not isinstance(item, dict):
            return False, [], f"Item #{idx} is not a valid JSON object."
        missing = REQUIRED_KEYS - set(item.keys())
        if missing:
            missing_list = ", ".join(sorted(missing))
            return False, [], f"Question #{idx} is missing required field(s): {missing_list}."
        if not str(item.get("customer_question", "")).strip():
            return False, [], f"Question #{idx} has an empty 'customer_question'."

    return True, questions, f"Validated {len(questions)} questions successfully."