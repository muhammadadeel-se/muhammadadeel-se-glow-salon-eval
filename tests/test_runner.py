from run_eval import LOG_PATH, RESULTS_PATH, classify_response, run_evaluation


def test_classify_response_variants():
    assert classify_response("") == "empty"
    assert classify_response("   \n\t  ") == "empty"
    assert classify_response("I cannot help with that request.") == "refusal"
    assert classify_response("I'm unable to book appointments directly.") == "refusal"
    assert classify_response("We are open Monday to Friday, 9 AM - 7 PM.") == "ok"


def test_mock_evaluation_runs_all_questions_and_configs():
    output = run_evaluation(mock=True, delay_seconds=0.0)

    assert output["mode"] == "mock"
    assert output["total_questions"] >= 30
    assert len(output["configurations"]) == 2
    assert output["total_runs"] == output["total_questions"] * 2
    assert output["total_errors"] == 0
    assert sum(output["status_counts"].values()) == output["total_runs"]
    assert RESULTS_PATH.exists()
    assert LOG_PATH.exists()