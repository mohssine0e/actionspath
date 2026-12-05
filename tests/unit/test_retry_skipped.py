"""Retrying skipped scenarios must leave the chapter route alone."""

from copy import deepcopy
from unittest.mock import MagicMock, patch

from actionspath.cli import browse_chapters, interactive_scenarios, retry_skipped_scenarios
from actionspath.content import load_chapter
from actionspath.utils.progress import (
    get_active_session, load_progress, record_scenario_attempt,
    mark_section_completed, save_scenario_state, set_active_session,
)


def test_retry_quit_preserves_lesson_position():
    chapter = load_chapter(2)
    scenario = chapter["scenarios"][0]
    record_scenario_attempt(2, scenario["id"], skipped=True)
    save_scenario_state(2, 1, set(), 0)
    set_active_session(2, "quiz")
    before = deepcopy(load_progress()["chapters"]["2"]["scenario_state"])

    engine = MagicMock()
    engine.start_scenario.return_value.success = True
    engine.current_context.hint_manager.hints_used = 0
    engine.current_context.hint_manager.ai_hints_used = 0
    with patch("actionspath.cli.create_scenario_engine", return_value=engine), \
         patch("actionspath.cli.get_command_input", return_value="q"), \
         patch("actionspath.cli.clear_screen"):
        assert interactive_scenarios(2, [scenario], chapter["chapter"], review_only=True) == "quit"

    assert load_progress()["chapters"]["2"]["scenario_state"] == before
    assert get_active_session() == {"chapter": 2, "section": "quiz"}


def test_retry_success_clears_skip_without_awarding_xp_or_advancing():
    chapter = load_chapter(2)
    scenario = chapter["scenarios"][0]
    record_scenario_attempt(2, scenario["id"], skipped=True)
    save_scenario_state(2, 1, set(), 0)
    set_active_session(2, "quiz")
    before = deepcopy(load_progress()["chapters"]["2"]["scenario_state"])

    engine = MagicMock()
    engine.start_scenario.return_value.success = True
    engine.validate_solution.return_value.success = True
    engine.calculate_score.return_value = 20
    engine.current_context.hint_manager.hints_used = 0
    engine.current_context.hint_manager.ai_hints_used = 0
    with patch("actionspath.cli.create_scenario_engine", return_value=engine), \
         patch("actionspath.cli.get_command_input", return_value="v"), \
         patch("actionspath.cli.update_gamification_data") as award, \
         patch("builtins.input", return_value=""), \
         patch("actionspath.cli.clear_screen"):
        assert interactive_scenarios(2, [scenario], chapter["chapter"], review_only=True) == "passed"

    record = load_progress()["chapters"]["2"]
    assert record["scenario_state"] == before
    assert record["scenario_metrics"][scenario["id"]]["passed"] is True
    assert record["scenario_metrics"][scenario["id"]]["skipped"] is False
    assert get_active_session() == {"chapter": 2, "section": "quiz"}
    award.assert_not_called()


def test_browse_retry_returns_to_browser():
    with patch("actionspath.cli.retry_skipped_scenarios") as retry, \
         patch("actionspath.cli.run_chapter") as advance, \
         patch("builtins.input", side_effect=["r 2", "q"]), \
         patch("actionspath.cli.clear_screen"):
        browse_chapters()
    retry.assert_called_once_with(2)
    advance.assert_not_called()


def test_untracked_chapter_can_replay_any_scenario():
    mark_section_completed(2, "scenarios")
    with patch("actionspath.cli.interactive_scenarios", return_value="quit") as replay, \
         patch("builtins.input", side_effect=["1", "q"]), \
         patch("actionspath.cli.clear_screen"):
        retry_skipped_scenarios(2)
    assert replay.call_args.kwargs["review_only"] is True
    assert replay.call_args.args[1][0]["id"] == load_chapter(2)["scenarios"][0]["id"]
