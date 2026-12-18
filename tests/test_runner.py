from run_eval import LOG_PATH, RESULTS_PATH, run_evaluation


def test_mock_evaluation_runs_all_questions_and_configs():
    output = run_evaluation(mock=True, delay_seconds=0.0)

    assert output["mode"] == "mock"
    assert output["total_questions"] >= 30
    assert len(output["configurations"]) == 2
    assert output["total_runs"] == output["total_questions"] * 2
    assert output["total_errors"] == 0
    assert RESULTS_PATH.exists()
    assert LOG_PATH.exists()