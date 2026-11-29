"""Decision practice runs through the existing stage and keeps its progress ID."""

from unittest.mock import MagicMock, patch

import pytest

from actionspath.cicd.validator import validate_practice_decision
from actionspath.cli import interactive_practice
from actionspath.content.loader import load_chapter


@pytest.mark.parametrize("chapter_num,practice_index", [(2, 0), (1, 1)])
def test_decision_retries_and_passes_without_shell(monkeypatch, chapter_num, practice_index):
    chapter = load_chapter(chapter_num)
    practice = chapter["command_practice"][practice_index]
    assert practice["id"] == f"cmd-0{practice_index + 1}"
    spec = practice["validation"]
    correct = chr(65 + spec["options"].index(spec["correct"]))
    wrong = next(letter for letter in "ABC" if letter != correct)
    assert not validate_practice_decision(wrong, spec)
    assert validate_practice_decision(correct, spec)

    responses = iter([wrong.lower(), "", correct.lower(), ""])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(responses))
    with patch("actionspath.cli.get_console", return_value=MagicMock()), \
         patch("actionspath.cli.execute_command") as execute, \
         patch("actionspath.cli.WorkspaceManager") as workspace, \
         patch("actionspath.cli.update_gamification_data", return_value={}) as award:
        outcome = interactive_practice(chapter_num, [practice], chapter["chapter"])
    assert outcome == "passed"
    execute.assert_not_called()
    workspace.assert_not_called()
    award.assert_not_called()  # Retry teaches, but earns no first-try points.
