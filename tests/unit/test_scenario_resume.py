"""Scenario resume behavior for saved skips and explicit confirmation."""

from unittest.mock import MagicMock, patch

from actionspath.cli import interactive_scenarios
from actionspath.content import load_chapter
from actionspath.utils.progress import (
    load_progress,
    mark_section_completed,
    record_scenario_attempt,
    save_scenario_state,
)


def test_chapter_two_reopens_skipped_scenarios_instead_of_jumping_to_quiz():
    chapter = load_chapter(2)
    for item in chapter["scenarios"]:
        record_scenario_attempt(2, item["id"], skipped=True)
    save_scenario_state(2, 2, set(), 0)

    engine = MagicMock()
    engine.start_scenario.return_value.success = True
    engine.current_context.hint_manager.hints_used = 0
    engine.current_context.hint_manager.ai_hints_used = 0
    with patch("actionspath.cli.create_scenario_engine", return_value=engine), \
         patch("actionspath.cli.get_command_input", return_value="q") as command, \
         patch("actionspath.cli.clear_screen"):
        assert interactive_scenarios(2, chapter["scenarios"], chapter["chapter"]) == "quit"

    command.assert_called_once()
    assert engine.start_scenario.call_args.args[0]["id"] == "fix-circular-dependency"
    assert engine.start_scenario.call_args.kwargs["fresh"] is True
    assert "current_id" not in load_progress()["chapters"]["2"]["scenario_state"]


def test_skip_needs_confirmation():
    chapter = load_chapter(2)
    engine = MagicMock()
    engine.start_scenario.return_value.success = True
    engine.current_context.hint_manager.hints_used = 0
    engine.current_context.hint_manager.ai_hints_used = 0
    with patch("actionspath.cli.create_scenario_engine", return_value=engine), \
         patch("actionspath.cli.get_command_input", side_effect=["s", "q"]), \
         patch("builtins.input", return_value="n"), \
         patch("actionspath.cli.clear_screen"):
        assert interactive_scenarios(2, chapter["scenarios"], chapter["chapter"]) == "quit"

    engine.skip_scenario.assert_not_called()
    assert "scenario_metrics" not in load_progress().get("chapters", {}).get("2", {})


def test_replaying_partly_solved_section_does_not_award_old_points_again():
    chapter = load_chapter(2)
    record_scenario_attempt(2, chapter["scenarios"][0]["id"], passed=True)
    record_scenario_attempt(2, chapter["scenarios"][1]["id"], skipped=True)
    save_scenario_state(2, 2, {0}, 20)
    mark_section_completed(2, "scenarios")

    engine = MagicMock()
    engine.start_scenario.return_value.success = True
    engine.current_context.hint_manager.hints_used = 0
    engine.current_context.hint_manager.ai_hints_used = 0
    with patch("actionspath.cli.create_scenario_engine", return_value=engine), \
         patch("actionspath.cli.get_command_input", return_value="s"), \
         patch("builtins.input", side_effect=["y", ""]), \
         patch("actionspath.cli.update_gamification_data") as award, \
         patch("actionspath.cli.clear_screen"):
        assert interactive_scenarios(2, chapter["scenarios"], chapter["chapter"]) == "skipped"
    award.assert_not_called()
