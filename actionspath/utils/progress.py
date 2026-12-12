"""Progress tracking for ActionsPath."""

import json
import logging
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 2
logger = logging.getLogger(__name__)


class UnsupportedProgressVersion(ValueError):
    """A newer progress format must not be silently overwritten."""


def _valid_progress_shape(data: Any) -> bool:
    if not isinstance(data, dict):
        return False
    version = data.get("schema_version", 1)
    if type(version) is not int or version < 1:
        return False
    if version > SCHEMA_VERSION:
        raise UnsupportedProgressVersion(
            f"Progress schema version {version} is newer than supported version {SCHEMA_VERSION}"
        )
    chapters = data.get("chapters", {})
    return isinstance(chapters, dict) and all(isinstance(key, str) and isinstance(value, dict)
                                             for key, value in chapters.items())


def _upgrade_progress(data: dict[str, Any]) -> dict[str, Any]:
    """Keep legacy completion history without inventing mastery evidence."""
    data.setdefault("chapters", {})
    _remove_saved_command_history(data)
    if data.get("schema_version", 1) >= SCHEMA_VERSION:
        return data
    for chapter in data.get("chapters", {}).values():
        results = chapter.setdefault("section_results", {})
        for section in ("concepts", "practice", "scenarios", "quiz"):
            if chapter.get(f"{section}_completed") and section not in results:
                results[section] = {"status": "passed" if section == "concepts" else "attempted", "legacy": True}
        if chapter.get("section") == "completed":
            chapter.setdefault("finished", True)
    data["schema_version"] = SCHEMA_VERSION
    return data


def _remove_saved_command_history(data: dict[str, Any]) -> None:
    """Discard legacy scenario command text/output from loaded progress."""
    for chapter in data.get("chapters", {}).values():
        state = chapter.get("scenario_state")
        if isinstance(state, dict):
            current = state.get("current_scenario")
            if isinstance(current, dict):
                current.pop("command_history", None)


def get_progress_dir() -> Path:
    """Get the ActionsPath data directory (~/.actionspath)."""
    return Path.home() / ".actionspath"


def get_progress_file() -> Path:
    """Get the progress file path."""
    return get_progress_dir() / "progress.json"


def get_recall_state(module: int) -> dict[str, Any]:
    """Return the optional module recall record without changing course navigation."""
    state = load_progress().get("recall", {}).get(str(module), {})
    return state if isinstance(state, dict) else {}


def record_recall_attempt(module: int, passed: bool, missed: list[str], hints_used: int = 0) -> None:
    """Schedule another attempt while keeping the learner's files outside progress JSON."""
    if module not in range(1, 7):
        raise ValueError("Module number must be between 1 and 6")
    data = load_progress()
    state = data.setdefault("recall", {}).setdefault(str(module), {})
    now = datetime.now(timezone.utc)
    prior_successes = int(state.get("successes", 0))
    try:
        previous_due = datetime.fromisoformat(state["due_at"])
        if previous_due.tzinfo is None:
            previous_due = previous_due.replace(tzinfo=timezone.utc)
        spaced = previous_due <= now
    except (KeyError, TypeError, ValueError):
        spaced = True
    successes = (prior_successes + 1 if spaced else max(1, prior_successes)) if passed else 0
    delay = 7 if successes >= 2 else 3 if passed else 1
    state.update({
        "attempts": int(state.get("attempts", 0)) + 1,
        "passed": bool(passed or state.get("passed")),
        "last_passed": bool(passed),
        "successes": successes,
        "missed": sorted(set(missed)),
        "hints_used": max(0, hints_used),
        "last_attempt_at": now.isoformat(),
        "due_at": (now + timedelta(days=delay)).isoformat(),
    })
    data["schema_version"] = SCHEMA_VERSION
    _write_progress(data)


def get_due_recall_modules() -> list[int]:
    """Return attempted exercises due for a fresh try, ordered by module."""
    now = datetime.now(timezone.utc)
    records = load_progress().get("recall", {})
    if not isinstance(records, dict):
        return []
    due = []
    for key, state in records.items():
        if not isinstance(state, dict) or not key.isdigit() or int(key) not in range(1, 7):
            continue
        try:
            at = datetime.fromisoformat(state["due_at"])
            if at.tzinfo is None:
                at = at.replace(tzinfo=timezone.utc)
            if at <= now:
                due.append(int(key))
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(due)


def _write_progress(data: dict[str, Any]) -> None:
    """Replace the progress file only after a complete JSON document is on disk."""
    progress_file = get_progress_file()
    progress_file.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=".progress-", suffix=".tmp", dir=progress_file.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        if progress_file.is_file():
            try:
                previous = json.loads(progress_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError, UnicodeError):
                previous = None
            if _valid_progress_shape(previous):
                _remove_saved_command_history(previous)
                backup_fd, backup_temp = tempfile.mkstemp(prefix=".progress-backup-", suffix=".tmp", dir=progress_file.parent)
                try:
                    with os.fdopen(backup_fd, "w", encoding="utf-8") as stream:
                        json.dump(previous, stream, indent=2)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(backup_temp, progress_file.with_suffix(".json.bak"))
                finally:
                    Path(backup_temp).unlink(missing_ok=True)
        os.replace(temporary_name, progress_file)
    except BaseException:
        Path(temporary_name).unlink(missing_ok=True)
        raise


def load_progress() -> dict[str, Any]:
    """Load progress data from file.

    Returns:
        Progress dictionary with structure:
        {
            "active_chapter": 1,
            "active_section": "concepts",
            "chapters": {
                "1": {
                    "current_concept": 0,
                    "section": "concepts",
                    "concepts_completed": false,
                    "practice_completed": false
                },
                ...
            }
        }
    """
    progress_file = get_progress_file()

    for candidate in (progress_file, progress_file.with_suffix(".json.bak")):
        try:
            with open(candidate, "r", encoding="utf-8") as stream:
                data = json.load(stream)
            if _valid_progress_shape(data):
                if candidate != progress_file:
                    logger.warning("Progress file unavailable or invalid; loaded last-known-good backup")
                return _upgrade_progress(data)
        except (json.JSONDecodeError, OSError, UnicodeError):
            continue
    return {"chapters": {}}


def save_progress(chapter: int, concept_index: int) -> None:
    """Save progress for a chapter.

    Args:
        chapter: Chapter number.
        concept_index: Current concept index (0-based).
    """
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)

    progress = load_progress()

    if "chapters" not in progress:
        progress["chapters"] = {}

    chapter_key = str(chapter)
    if chapter_key not in progress["chapters"]:
        progress["chapters"][chapter_key] = {}

    progress["chapters"][chapter_key]["current_concept"] = concept_index

    progress_file = get_progress_file()
    _write_progress(progress)


def get_current_concept(chapter: int) -> int:
    """Get the current concept index for a chapter.

    Args:
        chapter: Chapter number.

    Returns:
        Current concept index (0-based), or 0 if no progress saved.
    """
    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        return 0

    if chapter_key not in progress["chapters"]:
        return 0

    return progress["chapters"][chapter_key].get("current_concept", 0)


def clear_progress(chapter: int | None = None) -> None:
    """Clear progress for a chapter or all chapters.

    Args:
        chapter: Chapter number to clear, or None to clear all.
    """
    progress_file = get_progress_file()

    if chapter is None:
        # Clear all progress
        progress_file.unlink(missing_ok=True)
        progress_file.with_suffix(".json.bak").unlink(missing_ok=True)
        return

    if not progress_file.exists() and not progress_file.with_suffix(".json.bak").exists():
        return

    # Clear specific chapter
    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" in progress and chapter_key in progress["chapters"]:
        del progress["chapters"][chapter_key]

    # Also clear active session if it matches
    if progress.get("active_chapter") == chapter:
        progress.pop("active_chapter", None)
        progress.pop("active_section", None)

    _write_progress(progress)


def get_active_session() -> dict[str, Any] | None:
    """Get the current active learning session.

    Returns:
        Dictionary with {"chapter": int, "section": str} or None if no active session.
        Section is one of: "concepts", "practice"
    """
    progress = load_progress()

    active_chapter = progress.get("active_chapter")
    active_section = progress.get("active_section")

    if active_chapter is None:
        return None

    return {
        "chapter": active_chapter,
        "section": active_section or "concepts",
    }


def set_active_session(chapter: int, section: str) -> None:
    """Set the current active learning session.

    Args:
        chapter: Chapter number.
        section: Current section ("concepts" or "practice").
    """
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)

    progress = load_progress()
    progress["active_chapter"] = chapter
    progress["active_section"] = section

    progress_file = get_progress_file()
    _write_progress(progress)


def clear_active_session() -> None:
    """Clear the active session (user quit to menu)."""
    progress = load_progress()
    progress.pop("active_chapter", None)
    progress.pop("active_section", None)

    progress_file = get_progress_file()
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)

    _write_progress(progress)


def save_lab_completed(module_num: int) -> None:
    """Record completion of a module Boss Lab."""
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)
    progress = load_progress()
    if "labs" not in progress:
        progress["labs"] = {}
    progress["labs"][str(module_num)] = {"completed": True}
    progress_file = get_progress_file()
    _write_progress(progress)


def is_lab_completed(module_num: int) -> bool:
    """Check if a module Boss Lab has been completed."""
    progress = load_progress()
    labs = progress.get("labs", {})
    return bool(labs.get(str(module_num), {}).get("completed", False))


def get_completed_labs() -> list[int]:
    """Return list of completed module numbers (1-6)."""
    progress = load_progress()
    labs = progress.get("labs", {})
    completed = []
    for k, v in labs.items():
        if isinstance(v, dict) and v.get("completed"):
            try:
                completed.append(int(k))
            except ValueError:
                pass
    return sorted(completed)


def get_chapter_section(chapter: int) -> str:
    """Get the current section for a chapter.

    Args:
        chapter: Chapter number.

    Returns:
        Section name: "concepts", "practice", "scenarios", or "completed".
    """
    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        return "concepts"

    chapter_data = progress["chapters"].get(chapter_key, {})
    return chapter_data.get("section", "concepts")


def save_section_result(chapter: int, section: str, status: str, **metrics: Any) -> None:
    """Record actual performance separately from section navigation."""
    if status not in {"not_started", "in_progress", "attempted", "passed", "skipped", "failed"}:
        raise ValueError(f"Invalid section result: {status}")
    data = load_progress()
    chapter_data = data.setdefault("chapters", {}).setdefault(str(chapter), {})
    results = chapter_data.setdefault("section_results", {})
    previous = results.get(section)
    if previous and previous.get("status") in {"passed", "failed", "attempted", "skipped"}:
        chapter_data.setdefault("section_history", {}).setdefault(section, []).append(previous)
    results[section] = {
        "status": status, **metrics,
    }
    data["schema_version"] = SCHEMA_VERSION
    get_progress_dir().mkdir(parents=True, exist_ok=True)
    _write_progress(data)


def get_chapter_learning_status(chapter: int) -> dict[str, Any]:
    """Return finished and mastered independently."""
    ch = load_progress().get("chapters", {}).get(str(chapter), {})
    results = ch.get("section_results", {})
    history = ch.get("section_history", {})
    mastered = all(
        results.get(section, {}).get("status") == "passed"
        or any(attempt.get("status") == "passed" for attempt in history.get(section, []))
        for section in ("practice", "scenarios", "quiz")
    )
    return {"finished": bool(ch.get("finished") or ch.get("section") == "completed"),
            "mastered": mastered, "sections": results}


def record_scenario_attempt(chapter: int, scenario_id: str, passed: bool = False,
                            skipped: bool = False, hints_used: int = 0,
                            ai_hints_used: int = 0) -> None:
    """Keep validation attempts and help use even after a scenario is left."""
    data = load_progress()
    chapter_data = data.setdefault("chapters", {}).setdefault(str(chapter), {})
    metric = chapter_data.setdefault("scenario_metrics", {}).setdefault(scenario_id, {
        "attempts": 0, "passed": False, "first_try_passed": False,
        "skipped": False, "hints_used": 0, "ai_hints_used": 0,
    })
    if not skipped:
        metric["attempts"] += 1
    if passed:
        if not metric["passed"]:
            metric["first_try_passed"] = metric["attempts"] == 1
        metric["passed"] = True
        metric["skipped"] = False
    if skipped:
        metric["skipped"] = True
    metric["hints_used"] = max(metric["hints_used"], hints_used)
    metric["ai_hints_used"] = max(metric["ai_hints_used"], ai_hints_used)
    get_progress_dir().mkdir(parents=True, exist_ok=True)
    _write_progress(data)


def save_practice_state(chapter: int, current_index: int, completed: set[int], total_points: int,
                        attempts: dict[str, int] | None = None, hints: dict[str, int] | None = None,
                        skipped: set[int] | None = None) -> None:
    data = load_progress()
    data.setdefault("chapters", {}).setdefault(str(chapter), {})["practice_state"] = {
        "current_index": current_index, "completed": sorted(completed), "total_points": total_points,
        "attempts": attempts or {}, "hints": hints or {}, "skipped": sorted(skipped or set()),
    }
    get_progress_dir().mkdir(parents=True, exist_ok=True)
    _write_progress(data)


def load_practice_state(chapter: int) -> dict[str, Any] | None:
    return load_progress().get("chapters", {}).get(str(chapter), {}).get("practice_state")


def clear_practice_state(chapter: int) -> None:
    data = load_progress()
    ch = data.get("chapters", {}).get(str(chapter), {})
    state = ch.pop("practice_state", None)
    if state is not None:
        ch["practice_history"] = state
        _write_progress(data)


def mark_section_completed(chapter: int, section: str) -> None:
    """Mark a section as completed and advance to next section.

    Args:
        chapter: Chapter number.
        section: Section that was completed ("concepts", "practice", or "scenarios").
    """
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)

    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        progress["chapters"] = {}

    if chapter_key not in progress["chapters"]:
        progress["chapters"][chapter_key] = {}

    if section == "concepts":
        progress["chapters"][chapter_key]["concepts_completed"] = True
        progress["chapters"][chapter_key]["section"] = "practice"
        progress["active_section"] = "practice"
    elif section == "practice":
        progress["chapters"][chapter_key]["practice_completed"] = True
        progress["chapters"][chapter_key]["section"] = "scenarios"
        progress["active_section"] = "scenarios"
    elif section == "scenarios":
        progress["chapters"][chapter_key]["scenarios_completed"] = True
        progress["chapters"][chapter_key]["section"] = "quiz"
        progress["active_section"] = "quiz"
    elif section == "quiz":
        progress["chapters"][chapter_key]["quiz_completed"] = True
        progress["chapters"][chapter_key]["section"] = "completed"
        progress["chapters"][chapter_key]["finished"] = True
        # Advance active session to next chapter if available
        try:
            from actionspath.content.loader import get_available_chapters
            chapters = get_available_chapters()
            if chapter in chapters:
                idx = chapters.index(chapter)
                if idx < len(chapters) - 1:
                    next_chapter = chapters[idx + 1]
                    progress["active_chapter"] = next_chapter
                    progress["active_section"] = "concepts"
                else:
                    progress.pop("active_chapter", None)
                    progress.pop("active_section", None)
            else:
                progress.pop("active_chapter", None)
                progress.pop("active_section", None)
        except Exception:
            progress.pop("active_chapter", None)
            progress.pop("active_section", None)

    progress_file = get_progress_file()
    _write_progress(progress)


def is_section_completed(chapter: int, section: str) -> bool:
    """Check if a section has been completed.

    Args:
        chapter: Chapter number.
        section: Section to check ("concepts", "practice", or "scenarios").

    Returns:
        True if the section is completed.
    """
    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        return False

    chapter_data = progress["chapters"].get(chapter_key, {})

    if section == "concepts":
        return chapter_data.get("concepts_completed", False)
    elif section == "practice":
        return chapter_data.get("practice_completed", False)
    elif section == "scenarios":
        return chapter_data.get("scenarios_completed", False)
    elif section == "quiz":
        return chapter_data.get("quiz_completed", False)

    return False


def save_scenario_state(
    chapter: int,
    current_index: int,
    completed: set[int],
    total_points: int,
    hints_used: int = 0,
    ai_hints_used: int = 0,
    command_history: list[dict] | None = None,
    scenario_ids: list[str] | None = None,
    skipped_ids: set[str] | None = None,
) -> None:
    """Save scenario progress for a chapter.

    Args:
        chapter: Chapter number.
        current_index: Current scenario index (0-based).
        completed: Set of completed scenario indices.
        total_points: Points accumulated in scenarios section.
        hints_used: Number of static hints used in current scenario.
        ai_hints_used: Number of AI hints used in current scenario.
        command_history: Deprecated; ignored so local command output is not saved.
    """
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)

    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        progress["chapters"] = {}

    if chapter_key not in progress["chapters"]:
        progress["chapters"][chapter_key] = {}

    state = {
        "current_index": current_index,
        "completed": sorted(completed),
        "total_points": total_points,
        "current_scenario": {
            "hints_used": hints_used,
            "ai_hints_used": ai_hints_used,
        },
    }
    if scenario_ids is not None:
        state["current_id"] = scenario_ids[current_index] if current_index < len(scenario_ids) else None
        state["completed_ids"] = [scenario_ids[i] for i in sorted(completed) if 0 <= i < len(scenario_ids)]
        state["skipped_ids"] = sorted(skipped_ids or set())
    progress["chapters"][chapter_key]["scenario_state"] = state

    progress_file = get_progress_file()
    _write_progress(progress)


def load_scenario_state(chapter: int) -> dict[str, Any] | None:
    """Load saved scenario state for a chapter.

    Args:
        chapter: Chapter number.

    Returns:
        Dictionary with scenario state:
        - current_index: int
        - completed: list[int]
        - total_points: int
        - current_scenario: dict with hints_used and ai_hints_used
        Or None if no saved state.
    """
    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        return None

    chapter_data = progress["chapters"].get(chapter_key, {})
    return chapter_data.get("scenario_state")


def resolve_scenario_state(
    state: dict[str, Any] | None,
    scenario_ids: list[str],
    metrics: dict[str, dict] | None = None,
) -> tuple[int, set[int], set[str], int, dict | None]:
    """Resume by ID and revisit skipped or newly inserted scenarios."""
    if not isinstance(state, dict):
        return 0, set(), set(), 0, None
    total = len(scenario_ids)
    if isinstance(state.get("completed_ids"), list):
        completed = {i for i, item_id in enumerate(scenario_ids)
                     if item_id in state["completed_ids"]}
    else:
        completed = {i for i in state.get("completed", [])
                     if type(i) is int and 0 <= i < total}
    completed |= {i for i, item_id in enumerate(scenario_ids)
                  if isinstance((metrics or {}).get(item_id), dict)
                  and (metrics or {})[item_id].get("passed")}

    if isinstance(state.get("skipped_ids"), list):
        skipped_ids = set(state["skipped_ids"]) & set(scenario_ids)
    else:
        skipped_ids = {item_id for item_id, item in (metrics or {}).items()
                       if isinstance(item, dict) and item.get("skipped") and not item.get("passed")}
    skipped_ids -= {scenario_ids[i] for i in completed}
    skipped_ids -= {item_id for item_id, item in (metrics or {}).items()
                    if isinstance(item, dict) and item.get("passed")}

    current_id = state.get("current_id")
    if "current_id" in state:
        current = scenario_ids.index(current_id) if current_id in scenario_ids else total
    else:
        saved_index = state.get("current_index", 0)
        current = saved_index if type(saved_index) is int and 0 <= saved_index <= total else 0

    # New course items before the saved cursor must still be taught.
    untouched = [i for i, item_id in enumerate(scenario_ids)
                 if i not in completed and item_id not in skipped_ids]
    earlier = [i for i in untouched if i < current]
    if earlier:
        current = earlier[0]
    elif current >= total or current in completed or scenario_ids[current] in skipped_ids:
        current = untouched[0] if untouched else next(
            (i for i, item_id in enumerate(scenario_ids) if item_id in skipped_ids), total
        )
    resume = state.get("current_scenario") if (
        (current_id == scenario_ids[current] if "current_id" in state and current < total else
         current == state.get("current_index")) and
        current < total and scenario_ids[current] not in skipped_ids
    ) else None
    points = state.get("total_points", 0)
    return current, completed, skipped_ids, points if type(points) is int and points >= 0 else 0, resume


def seed_section_points(chapter: int, section: str, previous_points: int) -> None:
    """Preserve points already awarded before the score ledger existed."""
    data = load_progress()
    item = data.setdefault("chapters", {}).setdefault(str(chapter), {})
    key = f"{section}_best_score"
    if key not in item and item.get(f"{section}_completed"):
        item[key] = max(0, previous_points)
        _write_progress(data)


def record_section_points(chapter: int, section: str, points: int) -> int:
    """Return only the increase over a section's previously awarded score."""
    if section not in {"practice", "scenarios"} or type(points) is not int or points < 0:
        raise ValueError("Invalid section score")
    data = load_progress()
    item = data.setdefault("chapters", {}).setdefault(str(chapter), {})
    key = f"{section}_best_score"
    previous = item.get(key)
    # Existing completed sections without a checkpoint already received XP.
    if type(previous) is not int:
        previous = points if item.get(f"{section}_completed") else 0
    delta = max(0, points - previous)
    item[key] = max(previous, points)
    _write_progress(data)
    return delta


def clear_scenario_state(chapter: int) -> None:
    """Clear scenario state when section is completed.

    Args:
        chapter: Chapter number.
    """
    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        return

    if chapter_key not in progress["chapters"]:
        return

    if "scenario_state" in progress["chapters"][chapter_key]:
        del progress["chapters"][chapter_key]["scenario_state"]

        progress_file = get_progress_file()
        _write_progress(progress)


# Quiz state and error bank functions


def save_quiz_state(
    chapter: int,
    current_index: int,
    answers: dict[int, dict],
    total_points: int,
    hints_used: int = 0,
    question_keys: list[str] | None = None,
    wrong_attempts: dict[int, int] | None = None,
) -> None:
    """Save quiz progress for a chapter.

    Args:
        chapter: Chapter number.
        current_index: Current question index (0-based).
        answers: Dict mapping question index to answer details.
        total_points: Points accumulated so far.
        hints_used: Number of AI hints used.
    """
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)

    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        progress["chapters"] = {}

    if chapter_key not in progress["chapters"]:
        progress["chapters"][chapter_key] = {}

    # Convert int keys to strings for JSON serialization
    answers_serializable = {str(k): v for k, v in answers.items()}

    progress["chapters"][chapter_key]["quiz_state"] = {
        "current_index": current_index,
        "answers": answers_serializable,
        "total_points": total_points,
        "hints_used": hints_used,
        "question_keys": question_keys or [],
        "wrong_attempts": wrong_attempts or {},
    }

    progress_file = get_progress_file()
    _write_progress(progress)


def load_quiz_state(chapter: int) -> dict[str, Any] | None:
    """Load saved quiz state for a chapter.

    Args:
        chapter: Chapter number.

    Returns:
        Dictionary with quiz state:
        - current_index: int
        - answers: dict mapping question index to answer details
        - total_points: int
        - hints_used: int
        Or None if no saved state.
    """
    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        return None

    chapter_data = progress["chapters"].get(chapter_key, {})
    state = chapter_data.get("quiz_state")

    if state:
        # Convert string keys back to int
        state["answers"] = {int(k): v for k, v in state.get("answers", {}).items()}

    return state


def clear_quiz_state(chapter: int) -> None:
    """Clear quiz state when section is completed.

    Args:
        chapter: Chapter number.
    """
    progress = load_progress()
    chapter_key = str(chapter)

    if "chapters" not in progress:
        return

    if chapter_key not in progress["chapters"]:
        return

    if "quiz_state" in progress["chapters"][chapter_key]:
        del progress["chapters"][chapter_key]["quiz_state"]

        progress_file = get_progress_file()
        _write_progress(progress)


def save_to_error_bank(
    chapter: int,
    question_data: dict[str, Any],
    user_answer: str,
) -> None:
    """Save a question to the error bank (user got it wrong or skipped).

    Args:
        chapter: Source chapter number.
        question_data: Full question dictionary from chapter YAML.
        user_answer: The answer the user gave (or "skipped").
    """
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)

    progress = load_progress()

    if "error_bank" not in progress:
        progress["error_bank"] = []

    # Check if this exact question already exists (avoid duplicates)
    question_text = question_data.get("_question_key") or question_data.get("question", "")
    for existing in progress["error_bank"]:
        existing_key = existing.get("question_data", {}).get("_question_key") or existing.get("question_data", {}).get("question")
        if existing_key == question_text:
            # Update existing entry
            existing.setdefault("first_wrong_answer", existing.get("user_answer", user_answer))
            existing["user_answer"] = user_answer
            existing["last_wrong_at"] = datetime.now(timezone.utc).isoformat()
            existing["next_review"] = (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
            existing["attempt_count"] = existing.get("attempt_count", 1) + 1
            progress_file = get_progress_file()
            _write_progress(progress)
            return

    # Add new entry
    progress["error_bank"].append({
        "question_data": question_data,
        "source_chapter": chapter,
        "user_answer": user_answer,
        "first_wrong_answer": user_answer,
        "added_at": datetime.now(timezone.utc).isoformat(),
        "last_wrong_at": datetime.now(timezone.utc).isoformat(),
        "next_review": (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat(),
        "attempt_count": 1,
    })

    # Limit error bank size to 100 questions (remove oldest)
    if len(progress["error_bank"]) > 100:
        progress["error_bank"] = progress["error_bank"][-100:]

    progress_file = get_progress_file()
    _write_progress(progress)


def load_error_bank() -> list[dict[str, Any]]:
    """Load all errors from the error bank.

    Returns:
        List of error entries with question_data, source_chapter, user_answer, etc.
    """
    progress = load_progress()
    return progress.get("error_bank", [])


def get_error_bank_questions(
    count: int,
    exclude_chapter: int | None = None,
    due_only: bool = True,
) -> list[dict[str, Any]]:
    """Get random questions from error bank for 20% mix.

    Args:
        count: Number of questions to retrieve.
        exclude_chapter: Optional chapter to exclude (current chapter).

    Returns:
        List of question_data dictionaries from error bank.
    """
    import random

    error_bank = load_error_bank()

    # Filter out questions from excluded chapter if specified
    if exclude_chapter is not None:
        error_bank = [
            e for e in error_bank
            if e.get("source_chapter") != exclude_chapter
        ]

    if due_only:
        today = datetime.now(timezone.utc).date().isoformat()
        error_bank = [e for e in error_bank if e.get("next_review", today) <= today]

    if not error_bank:
        return []

    # Randomly select up to count questions
    selected = random.sample(error_bank, min(count, len(error_bank)))

    # Keep origin for a direct route back to the lesson.
    return [{**e["question_data"], "_source_chapter": e.get("source_chapter")} for e in selected]


def remove_from_error_bank(question_text: str) -> None:
    """Remove a question from error bank when user answers correctly.

    Args:
        question_text: The question text to remove.
    """
    progress = load_progress()

    if "error_bank" not in progress:
        return

    # Filter out the question
    progress["error_bank"] = [
        e for e in progress["error_bank"]
        if e.get("question_data", {}).get("question") != question_text
    ]

    progress_file = get_progress_file()
    _write_progress(progress)


def record_review_success(question_key: str) -> bool:
    """Retire a weak question only on a later, due recall."""
    data = load_progress()
    today = datetime.now(timezone.utc).date().isoformat()
    remaining = []
    retired = False
    for entry in data.get("error_bank", []):
        q = entry.get("question_data", {})
        key = q.get("_question_key") or q.get("question")
        if key == question_key and entry.get("next_review", today) <= today:
            retired = True
            data.setdefault("review_history", []).append({
                "question_key": key,
                "source_chapter": entry.get("source_chapter"),
                "wrong_attempts": entry.get("attempt_count", 1),
                "recalled_at": datetime.now(timezone.utc).isoformat(),
            })
        else:
            remaining.append(entry)
    if retired:
        data["error_bank"] = remaining
        _write_progress(data)
    return retired


def get_due_review_count() -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    return sum(entry.get("next_review", today) <= today for entry in load_error_bank())


def get_later_recall_count() -> int:
    """Count weak questions answered correctly in a later review."""
    return len(load_progress().get("review_history", []))


def get_first_try_summary() -> dict[str, int]:
    """Summarize first attempts from the latest completed result per section."""
    correct = total = 0
    for chapter in load_progress().get("chapters", {}).values():
        results = chapter.get("section_results", {})
        history = chapter.get("section_history", {})
        for section in ("practice", "scenarios", "quiz"):
            attempts = [*history.get(section, []), results.get(section, {})]
            measured = next((item for item in reversed(attempts) if item.get("total_items")), None)
            if measured:
                correct += measured.get("first_try_correct", 0)
                total += measured["total_items"]
    return {"correct": correct, "total": total,
            "percentage": round(100 * correct / total) if total else 0}


# Time estimation constants (minutes per item)
TIME_PER_CONCEPT = 3
TIME_PER_PRACTICE = 4
TIME_PER_SCENARIO = 12
TIME_PER_QUIZ_QUESTION = 1.5

# Section completion weights for chapter progress
SECTION_WEIGHTS = {
    "concepts": 0.20,
    "practice": 0.25,
    "scenarios": 0.35,
    "quiz": 0.20,
}


def get_course_progress(total_chapters: int) -> dict[str, Any]:
    """Calculate overall course progress.

    Args:
        total_chapters: Total number of chapters in the course.

    Returns:
        Dictionary with:
        - completed_chapters: Number of fully completed chapters
        - total_chapters: Total chapters in course
        - percentage: Completion percentage (0-100)
        - current_chapter: Current active chapter or None
        - current_section: Current active section or None
    """
    progress = load_progress()

    completed_chapters = 0
    chapters_data = progress.get("chapters", {})

    for chapter_key, chapter_data in chapters_data.items():
        # Exclude Chapter 0 from course completion counts
        if str(chapter_key) in ("0", "chapter_0"):
            continue
        if chapter_data.get("section") == "completed":
            completed_chapters += 1

    percentage = int((completed_chapters / total_chapters) * 100) if total_chapters > 0 else 0

    return {
        "completed_chapters": completed_chapters,
        "total_chapters": total_chapters,
        "percentage": percentage,
        "current_chapter": progress.get("active_chapter"),
        "current_section": progress.get("active_section"),
    }


def get_chapter_progress(chapter: int) -> dict[str, Any]:
    """Calculate progress within a specific chapter.

    Args:
        chapter: Chapter number.

    Returns:
        Dictionary with:
        - completed_sections: Number of completed sections (0-4)
        - total_sections: Always 4
        - current_section: Current section name
        - percentage: Weighted completion percentage
    """
    progress = load_progress()
    chapter_key = str(chapter)
    chapter_data = progress.get("chapters", {}).get(chapter_key, {})

    current_section = chapter_data.get("section", "concepts")

    # Count completed sections
    completed_sections = 0
    percentage = 0.0

    if chapter_data.get("concepts_completed", False):
        completed_sections += 1
        percentage += SECTION_WEIGHTS["concepts"]

    if chapter_data.get("practice_completed", False):
        completed_sections += 1
        percentage += SECTION_WEIGHTS["practice"]

    if chapter_data.get("scenarios_completed", False):
        completed_sections += 1
        percentage += SECTION_WEIGHTS["scenarios"]

    if chapter_data.get("quiz_completed", False):
        completed_sections += 1
        percentage += SECTION_WEIGHTS["quiz"]

    return {
        "completed_sections": completed_sections,
        "total_sections": 4,
        "current_section": current_section,
        "percentage": int(percentage * 100),
    }


def estimate_chapter_time(content_counts: dict[str, int]) -> int:
    """Estimate total minutes to complete a chapter.

    Args:
        content_counts: Dict with concepts, practices, scenarios, quiz_questions counts.

    Returns:
        Estimated minutes to complete the chapter.
    """
    concepts = content_counts.get("concepts", 0)
    practices = content_counts.get("practices", 0)
    scenarios = content_counts.get("scenarios", 0)
    quiz_questions = content_counts.get("quiz_questions", 0)

    total_minutes = (
        concepts * TIME_PER_CONCEPT +
        practices * TIME_PER_PRACTICE +
        scenarios * TIME_PER_SCENARIO +
        quiz_questions * TIME_PER_QUIZ_QUESTION
    )

    return int(total_minutes)


def estimate_course_time_remaining(
    chapters_content: dict[int, dict[str, int]],
) -> int:
    """Estimate minutes remaining to complete the entire course.

    Args:
        chapters_content: Dict mapping chapter number to content counts.

    Returns:
        Estimated minutes remaining.
    """
    progress = load_progress()
    chapters_data = progress.get("chapters", {})

    total_remaining = 0

    for chapter_num, content_counts in chapters_content.items():
        # Exclude Chapter 0 from course time remaining estimate
        if chapter_num == 0 or str(chapter_num) == "0":
            continue

        chapter_key = str(chapter_num)
        chapter_data = chapters_data.get(chapter_key, {})

        # If chapter is completed, skip it
        if chapter_data.get("section") == "completed":
            continue

        # Calculate time for remaining sections
        chapter_time = estimate_chapter_time_remaining(
            chapter_num,
            content_counts,
            chapter_data.get("section", "concepts"),
        )
        total_remaining += chapter_time

    return total_remaining


def estimate_chapter_time_remaining(
    chapter: int,
    content_counts: dict[str, int],
    current_section: str | None = None,
) -> int:
    """Estimate minutes remaining for a chapter.

    Args:
        chapter: Chapter number.
        content_counts: Content counts for this chapter.
        current_section: Current section (if None, loads from progress).

    Returns:
        Estimated minutes remaining.
    """
    if current_section is None:
        progress = load_progress()
        chapter_key = str(chapter)
        chapter_data = progress.get("chapters", {}).get(chapter_key, {})
        current_section = chapter_data.get("section", "concepts")

    concepts = content_counts.get("concepts", 0)
    practices = content_counts.get("practices", 0)
    scenarios = content_counts.get("scenarios", 0)
    quiz_questions = content_counts.get("quiz_questions", 0)

    remaining = 0

    # Add time for each remaining section
    sections_order = ["concepts", "practice", "scenarios", "quiz", "completed"]

    try:
        current_index = sections_order.index(current_section)
    except ValueError:
        current_index = 0

    # Add partial time for current section (estimate 50% remaining)
    if current_section == "concepts":
        remaining += int(concepts * TIME_PER_CONCEPT * 0.5)
    elif current_section == "practice":
        remaining += int(practices * TIME_PER_PRACTICE * 0.5)
    elif current_section == "scenarios":
        remaining += int(scenarios * TIME_PER_SCENARIO * 0.5)
    elif current_section == "quiz":
        remaining += int(quiz_questions * TIME_PER_QUIZ_QUESTION * 0.5)

    # Add full time for sections after current
    if current_index < sections_order.index("practice"):
        remaining += int(practices * TIME_PER_PRACTICE)
    if current_index < sections_order.index("scenarios"):
        remaining += int(scenarios * TIME_PER_SCENARIO)
    if current_index < sections_order.index("quiz"):
        remaining += int(quiz_questions * TIME_PER_QUIZ_QUESTION)

    return remaining


# ==================== Gamification Functions ====================


def _get_gamification_data() -> dict[str, Any]:
    """Get gamification data from progress, initializing if needed.

    Returns:
        Gamification dict with total_score, current_level, level_name, streak.
    """
    from actionspath.gamification.levels import get_level_for_score

    progress = load_progress()

    if "gamification" not in progress:
        # Initialize with defaults
        level_info = get_level_for_score(0)
        progress["gamification"] = {
            "total_score": 0,
            "current_level": level_info["level"],
            "level_name": level_info["name"],
            "streak": {
                "current": 0,
                "longest": 0,
                "last_active_date": None,
            },
        }

    return progress["gamification"]


def _save_gamification_data(gamification: dict[str, Any]) -> None:
    """Save gamification data to progress file.

    Args:
        gamification: Gamification dict to save.
    """
    progress_dir = get_progress_dir()
    progress_dir.mkdir(parents=True, exist_ok=True)

    progress = load_progress()
    progress["gamification"] = gamification

    progress_file = get_progress_file()
    _write_progress(progress)


def get_total_score() -> int:
    """Get total score across all chapters.

    Returns:
        Total accumulated score.
    """
    gamification = _get_gamification_data()
    return gamification.get("total_score", 0)


def get_gamification_status() -> dict[str, Any]:
    """Get current gamification status for display.

    Returns:
        Dictionary with:
        - total_score: int
        - current_level: int (1-12)
        - level_name: str
        - progress_to_next: tuple (current, needed)
        - streak: dict with current, longest, last_active_date
    """
    from actionspath.gamification.levels import get_progress_to_next_level

    gamification = _get_gamification_data()
    total_score = gamification.get("total_score", 0)
    streak = dict(gamification.get("streak", {}))
    last = streak.get("last_active_date")
    if last:
        try:
            if (datetime.now().date() - datetime.fromisoformat(last).date()).days > 1:
                streak["current"] = 0
        except ValueError:
            streak["current"] = 0

    return {
        "total_score": total_score,
        "current_level": gamification.get("current_level", 1),
        "level_name": gamification.get("level_name", "Pod Seedling"),
        "progress_to_next": get_progress_to_next_level(total_score),
        "streak": streak or {
            "current": 0,
            "longest": 0,
            "last_active_date": None,
        },
    }


def add_points_to_total(points: int) -> dict[str, Any] | None:
    """Add points to total score and check for level up.

    Args:
        points: Points to add.

    Returns:
        Level-up info dict if level changed (with level, name, total_score),
        None otherwise.
    """
    from actionspath.gamification.levels import check_level_up, get_level_for_score

    if points <= 0:
        return None

    gamification = _get_gamification_data()
    old_score = gamification.get("total_score", 0)
    new_score = old_score + points

    gamification["total_score"] = new_score

    # Check for level up
    level_up = check_level_up(old_score, new_score)
    if level_up:
        gamification["current_level"] = level_up["level"]
        gamification["level_name"] = level_up["name"]

    _save_gamification_data(gamification)

    if level_up:
        return {
            "level": level_up["level"],
            "name": level_up["name"],
            "total_score": new_score,
        }
    return None


def record_activity() -> dict[str, Any] | None:
    """Record user activity and update streak.

    Call this when the app starts or user completes an activity.

    Returns:
        Streak milestone info if a milestone was reached (with milestone, current, longest),
        None otherwise.
    """
    from actionspath.gamification.streaks import update_streak

    gamification = _get_gamification_data()
    streak_data = gamification.get("streak", {})

    result = update_streak(
        last_active_date=streak_data.get("last_active_date"),
        current_streak=streak_data.get("current", 0),
        longest_streak=streak_data.get("longest", 0),
    )

    gamification["streak"] = {
        "current": result["current"],
        "longest": result["longest"],
        "last_active_date": result["last_active_date"],
    }

    _save_gamification_data(gamification)

    if result.get("milestone"):
        return {
            "milestone": result["milestone"],
            "current": result["current"],
            "longest": result["longest"],
        }
    return None


def update_gamification_data(points_earned: int) -> dict[str, Any]:
    """Update gamification state after earning points.

    This is the main function to call after completing sections.
    It updates total score, checks for level up, and updates streak.

    Args:
        points_earned: Points earned from the completed section.

    Returns:
        Dictionary with:
        - level_up: Level info if leveled up, None otherwise
        - streak_milestone: Milestone info if reached, None otherwise
        - total_score: New total score
        - current_level: Current level number
        - level_name: Current level name
    """
    level_up = add_points_to_total(points_earned)
    streak_milestone = record_activity()

    status = get_gamification_status()

    return {
        "level_up": level_up,
        "streak_milestone": streak_milestone,
        "total_score": status["total_score"],
        "current_level": status["current_level"],
        "level_name": status["level_name"],
    }
