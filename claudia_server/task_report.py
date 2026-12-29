"""The numbers of one task, the same for a bench task and any other: one line and where the time went.

The bench reports each of its tasks this way; task_status gives the same report for any task that has ended, so a
test run by hand is recorded like a bench run (the task's log itself stays in the tasks table on the server).
Everything here is read from the task's own log: nothing knows a device, a program or a goal.
"""

from __future__ import annotations

from typing import Any

# Parts of a task's time (the controller logs them at its end). The model's time holds the writing of compute
# scripts too, so compute is told on its own but not added to the others.
PARTS = (("model", "model_ms"), ("act", "act_ms"), ("observe", "observe_ms"), ("measure", "measure_ms"),
         ("check", "verify_ms"))
SECONDS = ("total_ms", "model_ms", "load_ms", "prompt_ms", "thinking_ms_est", "eval_ms", "first_token_ms_est",
           "compute_ms", "act_ms", "observe_ms", "measure_ms", "verify_ms")
COUNTS = ("model_answers", "batches", "observes", "computes", "measures", "verify_calls")


def effect_of(entry: dict[str, Any]) -> dict[str, Any]:
    result = entry.get("result")
    effect = result.get("effect") if isinstance(result, dict) else None
    return effect if isinstance(effect, dict) else {}


def task_metrics(row: dict[str, Any]) -> dict[str, Any]:
    """Numbers the controller's changes should move: turns, model calls, rejected answers, model problems."""
    log = row.get("log") or []
    return {
        "turns": row.get("turns") or 0,
        "steps_run": row.get("steps_run") or 0,
        "model_calls": sum(1 for e in log if e.get("model") and ("ms" in e or "model_problem" in e)),
        "rejected_answers": sum(1 for e in log if e.get("rejected")),
        "model_problems": sum(1 for e in log if e.get("model_problem")),
        # What the server measured after each batch (effect.py): batches that ran and changed nothing on the
        # screen, and batches the server itself had to follow up (another input path, the focus, a second look).
        "no_effect_batches": sum(1 for e in log if effect_of(e).get("screen_changed") is False),
        "follow_ups": sum(1 for e in log if effect_of(e).get("tried")),
        # Where the time went (the controller logs it at the task's end): the model's load, reading the prompt
        # with its pictures, thinking, writing; the device's looks and batches; the checker; and the memory held.
        **{k: v for e in log if isinstance(e.get("timing"), dict) for k, v in e["timing"].items()},
    }


def answers_by_model(row: dict[str, Any]) -> dict[str, int]:
    """How many plans and checks each model gave in this task, most first (compute scripts are counted in the
    timing's model_answers, not here)."""
    counts: dict[str, int] = {}
    for entry in row.get("log") or []:
        if entry.get("model") and "ms" in entry:
            counts[str(entry["model"])] = counts.get(str(entry["model"]), 0) + 1
    return dict(sorted(counts.items(), key=lambda item: -item[1]))


def _plural(count: int, one: str, many: str = "") -> str:
    return f"{count} {one if count == 1 else (many or one + 's')}"


def report(row: dict[str, Any]) -> dict[str, Any]:
    """One line for a task that has ended, as the bench gives one per task, and where its time went: seconds per
    part, each part's share of the whole, and the answers each model gave."""
    metrics = task_metrics(row)
    state, reason = str(row.get("state") or ""), row.get("reason")
    total_ms = metrics.get("total_ms")
    if not isinstance(total_ms, (int, float)):
        total_ms = max(0.0, float(row.get("updated_at") or 0) - float(row.get("created_at") or 0)) * 1000
    models = answers_by_model(row)
    words = [f"{state} ({reason})" if reason else state, f"{round(total_ms / 1000)} s",
             _plural(int(metrics["turns"]), "turn")]
    answers = int(metrics.get("model_answers") or sum(models.values()))
    if answers:
        words.append(_plural(answers, "model answer"))
    if models:
        # Which model made the plans: a task whose plans came from two models measured neither of them alone.
        words.append("plans from " + ", ".join(f"{name} {count}" for name, count in models.items()))
    for key, one in (("batches", "batch"), ("computes", "compute")):
        if metrics.get(key):
            words.append(_plural(int(metrics[key]), one, one + "es" if one == "batch" else ""))
    if metrics["steps_run"]:
        words.append(_plural(int(metrics["steps_run"]), "device step"))
    for key, one in (("rejected_answers", "rejected answer"), ("model_problems", "model problem")):
        if metrics[key]:
            words.append(_plural(int(metrics[key]), one))
    if metrics["no_effect_batches"]:
        words.append(f"{metrics['no_effect_batches']} batches changed nothing" if metrics["no_effect_batches"] > 1
                     else "1 batch changed nothing")
    if metrics["follow_ups"]:
        words.append(_plural(int(metrics["follow_ups"]), "follow-up"))
    seconds = {key[:-3] + "_s" if key.endswith("_ms") else key.replace("_ms_", "_s_"): round(metrics[key] / 1000, 1)
               for key in SECONDS if isinstance(metrics.get(key), (int, float))}
    share = {name: round(metrics[key] / total_ms, 2) for name, key in PARTS
             if total_ms and isinstance(metrics.get(key), (int, float))}
    counts = {key: metrics[key] for key in COUNTS if isinstance(metrics.get(key), (int, float))}
    out: dict[str, Any] = {"line": ", ".join(words), "seconds": seconds, "share": share, "counts": counts}
    if models:
        out["plans_by_model"] = models
    if isinstance(metrics.get("memory"), dict):
        out["memory_mb"] = metrics["memory"]
    return out
