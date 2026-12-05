"""The new pilot exercises run inside the existing learner quiz route."""

from unittest.mock import patch

import pytest

from actionspath.cli import interactive_quiz
from actionspath.content.loader import load_chapter


@pytest.mark.parametrize("chapter,kind,answer", [
    (2, "predict_execution", "deploy, package"),
    (3, "log_diagnosis", "B,C"),
])
def test_pilot_exercise_completes_through_quiz_route(chapter, kind, answer, monkeypatch):
    question = next(q for q in load_chapter(chapter)["quiz"]["questions"] if q["type"] == kind)
    responses = iter([answer, "", ""])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(responses))
    with patch("actionspath.cli.update_gamification_data", return_value={}):
        outcome = interactive_quiz(chapter, {"passing_score": 70, "questions": [question]},
                                   {"number": chapter, "title": "Pilot"})
    assert outcome.status == "passed"


def test_skipping_required_prediction_does_not_pass_quiz(monkeypatch):
    question = next(q for q in load_chapter(2)["quiz"]["questions"] if q["type"] == "predict_execution")
    responses = iter(["s", "", ""])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(responses))
    outcome = interactive_quiz(2, {"passing_score": 0, "questions": [question]},
                               {"number": 2, "title": "Pilot"})
    assert outcome.status == "failed"


@pytest.mark.parametrize("chapter,answers", [
    (2, ["A", "A", "A", "needs", "package,deploy",
         "compile,integration,report", "A", "package,preview,release", "A",
         "compile,unit,docs,site,artifact,site_index"]),
    (3, ["A", "B", "A", "A", "run", "B,C", "B,A", "A", "A,B,C", "A", "A,C,B"]),
])
def test_full_pilot_quiz_progresses_to_transfer_and_passes(chapter, answers, monkeypatch):
    content = load_chapter(chapter)
    questions = content["quiz"]["questions"]
    assert len(questions) == len(answers)
    assert [q["difficulty"] for q in questions[:2]] == ["foundation", "foundation"]
    assert all(q["difficulty"] == "transfer" for q in questions[-3:])
    responses = iter(part for answer in answers for part in (answer, ""))
    responses = iter([*responses, ""])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(responses))
    with patch("actionspath.cli.update_gamification_data", return_value={}):
        outcome = interactive_quiz(chapter, content["quiz"], content["chapter"])
    assert outcome.status == "passed"
    assert outcome.score == outcome.max_score == 10 * len(questions)
