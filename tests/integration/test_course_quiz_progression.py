"""Authored quiz progression and distractors across the complete course."""

import pytest

from actionspath.content.loader import load_chapter
from actionspath.quiz.engine import QuizEngine


@pytest.mark.parametrize("chapter", range(31))
def test_every_chapter_reaches_required_transfer(chapter):
    questions = load_chapter(chapter)["quiz"]["questions"]
    assert len(questions) >= 8
    levels = [q.get("difficulty") for q in questions]
    assert levels[:2] == ["foundation", "foundation"]
    assert levels[-2:] == ["transfer", "transfer"]
    required = (questions[-3], questions[-1]) if chapter in (2, 3) else questions[-2:]
    assert all(q.get("required_for_mastery") for q in required)


@pytest.mark.parametrize("chapter", [0, 1, *range(4, 31)])
def test_new_choices_accept_key_and_reject_every_distractor(chapter):
    questions = load_chapter(chapter)["quiz"]["questions"]
    new_choices = questions[-3:] if chapter in (0, 1) else questions[-4:]
    for question in new_choices:
        assert question["type"] == "multiple_choice"
        assert len(question["options"]) == 4
        assert len(set(question["options"])) == 4
        assert question["correct"] in question["options"]
        for index, option in enumerate(question["options"]):
            engine = QuizEngine(chapter, {"questions": [question]})
            engine.prepare_questions(error_bank_percent=0)
            result = engine.check_answer("ABCD"[index])
            assert result.correct == (option == question["correct"]), question["id"]
