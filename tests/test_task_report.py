import unittest
from claudia_server.task_report import report, task_metrics


def paint_test_row():
    """Representative task row: plans from two models, a compute step, a
    rejected answer, a batch that changed nothing, and the timing the controller logs at the end."""
    return {
        "task_id": "t1", "state": "failed", "reason": "time_limit", "turns": 11, "steps_run": 100,
        "created_at": 1000.0, "updated_at": 1588.3,
        "log": [
            {"turn": 0, "model": "planner-primary", "model_problem": "model_not_in_memory", "seconds": 0.0,
             "asking": "planner-fallback"},
            {"turn": 1, "model": "planner-fallback", "ms": 9611, "rejected": ["spot outside element 3"]},
            {"turn": 1, "model": "planner-primary", "ms": 6040, "result": {"status": "done"}},
            {"turn": 2, "compute": "c1", "round": 1, "script_chars": 4500},
            {"turn": 2, "model": "planner-primary", "ms": 6430, "result": {"status": "failed"}},
            {"turn": 9, "model": "planner-primary", "ms": 6733,
             "result": {"status": "done", "effect": {"screen_changed": False, "tried": ["looked_again"]}}},
            {"turn": 12, "timing": {"observe_ms": 4967, "observes": 4, "model_ms": 503376, "model_answers": 29,
                                    "load_ms": 191, "prompt_ms": 47259, "thinking_ms_est": 227812,
                                    "eval_ms": 443589, "act_ms": 76623, "batches": 8, "compute_ms": 193700,
                                    "computes": 3, "total_ms": 588313,
                                    "memory": {"planner-primary": {"total_mb": 20582, "gpu_mb": 20582}}}},
        ],
    }


def test_a_task_that_ended_gets_the_benchs_line_and_where_its_time_went():
    found = report(paint_test_row())
    assert found["line"] == ("failed (time_limit), 588 s, 11 turns, 29 model answers, "
                             "plans from planner-primary 3, planner-fallback 1, 8 batches, 3 computes, 100 device steps, "
                             "1 rejected answer, 1 model problem, 1 batch changed nothing, 1 follow-up")
    assert found["seconds"]["total_s"] == 588.3 and found["seconds"]["model_s"] == 503.4
    assert found["seconds"]["thinking_s_est"] == 227.8 and found["seconds"]["compute_s"] == 193.7
    # Each part's share of the whole: the model's time holds the writing of compute scripts, so compute is not
    # a share of its own.
    assert found["share"] == {"model": 0.86, "act": 0.13, "observe": 0.01}
    assert found["counts"] == {"model_answers": 29, "batches": 8, "observes": 4, "computes": 3}
    assert found["plans_by_model"] == {"planner-primary": 3, "planner-fallback": 1}
    assert found["memory_mb"]["planner-primary"]["gpu_mb"] == 20582


def test_a_task_without_timing_still_gets_its_line_from_its_own_clock():
    row = {"state": "done", "turns": 2, "steps_run": 3, "created_at": 10.0, "updated_at": 22.4,
           "log": [{"turn": 1, "model": "main", "ms": 900}, {"turn": 2, "model": "main", "ms": 700}]}
    found = report(row)
    assert found["line"] == "done, 12 s, 2 turns, 2 model answers, plans from main 2, 3 device steps"
    assert found["seconds"] == {} and found["share"] == {} and found["counts"] == {}
    assert task_metrics(row)["model_calls"] == 2


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(unittest.FunctionTestCase(value) for name, value in globals().items() if name.startswith("test_") and callable(value))
