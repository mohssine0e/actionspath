"""Unit tests for progress tracking."""

import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from actionspath.utils.progress import (
    load_progress,
    save_progress,
    save_section_result,
    record_scenario_attempt,
    get_first_try_summary,
    get_current_concept,
    clear_progress,
    get_progress_dir,
    get_progress_file,
    save_scenario_state,
    load_scenario_state,
    resolve_scenario_state,
    seed_section_points,
    record_section_points,
    mark_section_completed,
)


def test_finished_legacy_skip_checkpoint_reopens_first_skipped_scenario(tmp_path):
    progress_file = tmp_path / "progress.json"
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path), \
         patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
        for item_id in ("first", "second"):
            record_scenario_attempt(2, item_id, skipped=True)
        save_scenario_state(2, 2, set(), 0)
        state = load_scenario_state(2)
        metrics = load_progress()["chapters"]["2"]["scenario_metrics"]
        assert resolve_scenario_state(state, ["first", "second"], metrics)[:4] == (
            0, set(), {"first", "second"}, 0
        )


def test_scenario_checkpoint_uses_ids_and_visits_inserted_items(tmp_path):
    progress_file = tmp_path / "progress.json"
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path), \
         patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
        save_scenario_state(2, 2, {0}, 10, scenario_ids=["first", "skipped", "current"],
                            skipped_ids={"skipped"})
        state = load_scenario_state(2)
        assert resolve_scenario_state(state, ["first", "new", "skipped", "current"])[:4] == (
            1, {0}, {"skipped"}, 10
        )
        assert resolve_scenario_state(state, ["first", "skipped", "current"])[:4] == (
            2, {0}, {"skipped"}, 10
        )


def test_repaired_scenario_clears_skip_and_section_points_are_idempotent(tmp_path):
    progress_file = tmp_path / "progress.json"
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path), \
         patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
        record_scenario_attempt(2, "repair", skipped=True)
        record_scenario_attempt(2, "repair", passed=True)
        assert load_progress()["chapters"]["2"]["scenario_metrics"]["repair"]["skipped"] is False
        mark_section_completed(2, "scenarios")
        seed_section_points(2, "scenarios", 5)
        assert record_section_points(2, "scenarios", 10) == 5
        assert record_section_points(2, "scenarios", 10) == 0


def test_scenario_progress_drops_legacy_command_output(tmp_path):
    progress_file = tmp_path / "progress.json"
    old = {"chapters": {"2": {"scenario_state": {
        "current_index": 0, "current_scenario": {
            "hints_used": 1,
            "command_history": [{"command": "cat secret.txt", "output": "secret-value"}],
        },
    }}}}
    progress_file.write_text(json.dumps(old))
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path):
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            assert "command_history" not in load_progress()["chapters"]["2"]["scenario_state"]["current_scenario"]
            save_scenario_state(2, 0, set(), 0, command_history=[{"output": "another-secret"}])
    assert "secret-value" not in progress_file.read_text()
    assert "another-secret" not in progress_file.read_text()
    assert "secret-value" not in progress_file.with_suffix(".json.bak").read_text()


def test_section_retry_keeps_previous_result(tmp_path):
    progress_file = tmp_path / "progress.json"
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path):
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            save_section_result(1, "quiz", "failed", score=10)
            save_section_result(1, "quiz", "in_progress")
            save_section_result(1, "quiz", "passed", score=40)
            chapter = load_progress()["chapters"]["1"]
            assert chapter["section_results"]["quiz"] == {"status": "passed", "score": 40}
            assert chapter["section_history"]["quiz"] == [{"status": "failed", "score": 10}]


def test_retry_does_not_erase_previous_mastery(tmp_path):
    progress_file = tmp_path / "progress.json"
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path):
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            for section in ("practice", "scenarios", "quiz"):
                save_section_result(1, section, "passed")
            save_section_result(1, "quiz", "in_progress")
            save_section_result(1, "quiz", "failed")
            from actionspath.utils.progress import get_chapter_learning_status
            assert get_chapter_learning_status(1)["mastered"]


def test_scenario_metrics_survive_failed_validation_and_retry(tmp_path):
    progress_file = tmp_path / "progress.json"
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path):
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            record_scenario_attempt(1, "repair", hints_used=1)
            record_scenario_attempt(1, "repair", passed=True, hints_used=2)
            record_scenario_attempt(1, "other", skipped=True)
            metrics = load_progress()["chapters"]["1"]["scenario_metrics"]
            assert metrics["repair"] == {
                "attempts": 2, "passed": True, "first_try_passed": False,
                "skipped": False, "hints_used": 2, "ai_hints_used": 0,
            }
            assert metrics["other"]["skipped"]


def test_first_try_summary_uses_latest_measured_section_result(tmp_path):
    progress_file = tmp_path / "progress.json"
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path):
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            save_section_result(1, "quiz", "failed", first_try_correct=1, total_items=4)
            save_section_result(1, "quiz", "in_progress")
            assert get_first_try_summary() == {"correct": 1, "total": 4, "percentage": 25}
            save_section_result(1, "quiz", "passed", first_try_correct=3, total_items=4)
            assert get_first_try_summary() == {"correct": 3, "total": 4, "percentage": 75}


def test_interrupted_progress_write_preserves_previous_file(tmp_path):
    progress_file = tmp_path / "progress.json"
    original = '{"chapters": {"1": {"current_concept": 2}}}'
    progress_file.write_text(original)

    def fail_after_partial_write(_data, stream, indent):
        stream.write('{"chapters":')
        raise OSError("simulated interrupted write")

    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path):
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            with patch("actionspath.utils.progress.json.dump", side_effect=fail_after_partial_write):
                with pytest.raises(OSError, match="simulated interrupted write"):
                    save_progress(1, 3)

    assert progress_file.read_text() == original
    assert list(tmp_path.glob(".progress-*.tmp")) == []


def test_corrupt_progress_recovers_backup_and_reset_clears_it(tmp_path):
    progress_file = tmp_path / "progress.json"
    with patch("actionspath.utils.progress.get_progress_dir", return_value=tmp_path):
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            save_progress(1, 2)
            save_progress(1, 3)
            backup = progress_file.with_suffix(".json.bak")
            assert backup.is_file()
            progress_file.write_text('{"chapters":')
            assert get_current_concept(1) == 2
            save_progress(1, 4)
            assert get_current_concept(1) == 4
            assert json.loads(backup.read_text())["chapters"]["1"]["current_concept"] == 2
            clear_progress()
            assert not progress_file.exists()
            assert not backup.exists()
            assert load_progress() == {"chapters": {}}
            save_progress(1, 1)
            save_progress(1, 2)
            progress_file.unlink()
            clear_progress()
            assert not backup.exists()


class TestGetProgressDir:
    """Tests for get_progress_dir function."""

    def test_returns_path_in_home(self):
        """Test that progress dir is in user's home."""
        result = get_progress_dir()
        assert result.parent == Path.home()
        assert result.name == ".actionspath"


class TestLoadProgress:
    """Tests for load_progress function."""

    def test_returns_empty_when_no_file(self, tmp_path):
        """Test that missing file returns empty progress."""
        with patch("actionspath.utils.progress.get_progress_file", return_value=tmp_path / "nonexistent.json"):
            result = load_progress()
            assert result == {"chapters": {}}

    def test_loads_existing_progress(self, tmp_path):
        """Test loading existing progress file."""
        progress_file = tmp_path / "progress.json"
        progress_file.write_text('{"chapters": {"1": {"current_concept": 2}}}')

        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            result = load_progress()
            assert result["chapters"]["1"]["current_concept"] == 2

    def test_handles_corrupted_json(self, tmp_path):
        """Test that corrupted JSON returns empty progress."""
        progress_file = tmp_path / "progress.json"
        progress_file.write_text("not valid json {{{")

        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            result = load_progress()
            assert result == {"chapters": {}}

    def test_invalid_partial_main_uses_valid_backup(self, tmp_path):
        progress_file = tmp_path / "progress.json"
        progress_file.write_text('{"schema_version": 2, "chapters": []}')
        progress_file.with_suffix(".json.bak").write_text(
            '{"schema_version": 2, "chapters": {"2": {"current_concept": 3}}}'
        )
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            assert load_progress()["chapters"]["2"]["current_concept"] == 3

    def test_future_progress_version_is_preserved(self, tmp_path):
        from actionspath.utils.progress import UnsupportedProgressVersion

        progress_file = tmp_path / "progress.json"
        original = '{"schema_version": 99, "chapters": {}}'
        progress_file.write_text(original)
        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            with pytest.raises(UnsupportedProgressVersion):
                save_progress(1, 0)
        assert progress_file.read_text() == original


class TestSaveProgress:
    """Tests for save_progress function."""

    def test_creates_directory_and_file(self, tmp_path):
        """Test that save creates directory and file."""
        progress_dir = tmp_path / ".kubepath"
        progress_file = progress_dir / "progress.json"

        with patch("actionspath.utils.progress.get_progress_dir", return_value=progress_dir):
            with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
                save_progress(1, 3)

                assert progress_dir.exists()
                assert progress_file.exists()

                data = json.loads(progress_file.read_text())
                assert data["chapters"]["1"]["current_concept"] == 3

    def test_updates_existing_progress(self, tmp_path):
        """Test that save updates existing chapter progress."""
        progress_dir = tmp_path / ".kubepath"
        progress_dir.mkdir()
        progress_file = progress_dir / "progress.json"
        progress_file.write_text('{"chapters": {"1": {"current_concept": 0}}}')

        with patch("actionspath.utils.progress.get_progress_dir", return_value=progress_dir):
            with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
                save_progress(1, 5)

                data = json.loads(progress_file.read_text())
                assert data["chapters"]["1"]["current_concept"] == 5

    def test_preserves_other_chapters(self, tmp_path):
        """Test that saving one chapter preserves others."""
        progress_dir = tmp_path / ".kubepath"
        progress_dir.mkdir()
        progress_file = progress_dir / "progress.json"
        progress_file.write_text('{"chapters": {"1": {"current_concept": 2}}}')

        with patch("actionspath.utils.progress.get_progress_dir", return_value=progress_dir):
            with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
                save_progress(2, 1)

                data = json.loads(progress_file.read_text())
                assert data["chapters"]["1"]["current_concept"] == 2
                assert data["chapters"]["2"]["current_concept"] == 1


class TestGetCurrentConcept:
    """Tests for get_current_concept function."""

    def test_returns_zero_when_no_progress(self, tmp_path):
        """Test that missing progress returns 0."""
        with patch("actionspath.utils.progress.get_progress_file", return_value=tmp_path / "nonexistent.json"):
            result = get_current_concept(1)
            assert result == 0

    def test_returns_saved_index(self, tmp_path):
        """Test that saved index is returned."""
        progress_file = tmp_path / "progress.json"
        progress_file.write_text('{"chapters": {"1": {"current_concept": 3}}}')

        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            result = get_current_concept(1)
            assert result == 3

    def test_returns_zero_for_unknown_chapter(self, tmp_path):
        """Test that unknown chapter returns 0."""
        progress_file = tmp_path / "progress.json"
        progress_file.write_text('{"chapters": {"1": {"current_concept": 3}}}')

        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            result = get_current_concept(99)
            assert result == 0


class TestClearProgress:
    """Tests for clear_progress function."""

    def test_clear_specific_chapter(self, tmp_path):
        """Test clearing a specific chapter."""
        progress_dir = tmp_path / ".kubepath"
        progress_dir.mkdir()
        progress_file = progress_dir / "progress.json"
        progress_file.write_text('{"chapters": {"1": {"current_concept": 2}, "2": {"current_concept": 1}}}')

        with patch("actionspath.utils.progress.get_progress_dir", return_value=progress_dir):
            with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
                clear_progress(1)

                data = json.loads(progress_file.read_text())
                assert "1" not in data["chapters"]
                assert data["chapters"]["2"]["current_concept"] == 1

    def test_clear_all_progress(self, tmp_path):
        """Test clearing all progress."""
        progress_dir = tmp_path / ".kubepath"
        progress_dir.mkdir()
        progress_file = progress_dir / "progress.json"
        progress_file.write_text('{"chapters": {"1": {"current_concept": 2}}}')

        with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
            clear_progress(None)
            assert not progress_file.exists()

    def test_clear_nonexistent_file_no_error(self, tmp_path):
        """Test that clearing nonexistent file doesn't raise."""
        with patch("actionspath.utils.progress.get_progress_file", return_value=tmp_path / "nonexistent.json"):
            # Should not raise
            clear_progress(1)
            clear_progress(None)


class TestMarkSectionCompleted:
    """Tests for mark_section_completed session progression."""

    def test_quiz_completion_advances_to_next_chapter(self, tmp_path):
        """Test that completing quiz sets active_chapter to next chapter concepts."""
        from actionspath.utils.progress import mark_section_completed, load_progress

        progress_dir = tmp_path / ".actionspath"
        progress_dir.mkdir()
        progress_file = progress_dir / "progress.json"

        with patch("actionspath.utils.progress.get_progress_dir", return_value=progress_dir):
            with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
                with patch("actionspath.content.loader.get_available_chapters", return_value=[0, 1, 2]):
                    mark_section_completed(1, "quiz")

                    data = load_progress()
                    assert data["chapters"]["1"]["quiz_completed"] is True
                    assert data["chapters"]["1"]["section"] == "completed"
                    assert data["active_chapter"] == 2
                    assert data["active_section"] == "concepts"

    def test_quiz_completion_at_last_chapter_clears_active_session(self, tmp_path):
        """Test that completing quiz on final chapter clears active session."""
        from actionspath.utils.progress import mark_section_completed, load_progress

        progress_dir = tmp_path / ".actionspath"
        progress_dir.mkdir()
        progress_file = progress_dir / "progress.json"

        with patch("actionspath.utils.progress.get_progress_dir", return_value=progress_dir):
            with patch("actionspath.utils.progress.get_progress_file", return_value=progress_file):
                with patch("actionspath.content.loader.get_available_chapters", return_value=[1, 2]):
                    mark_section_completed(2, "quiz")

                    data = load_progress()
                    assert data["chapters"]["2"]["quiz_completed"] is True
                    assert data.get("active_chapter") is None
                    assert data.get("active_section") is None
