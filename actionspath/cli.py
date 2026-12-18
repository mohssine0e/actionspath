"""CLI application for ActionsPath."""

from dataclasses import dataclass
import time
import subprocess
import re
import sys
import typer
from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.input.defaults import create_input
from prompt_toolkit.output.defaults import create_output
from rich.panel import Panel
from rich.markup import escape
from rich.text import Text

from actionspath.console import get_console, print_banner, clear_screen
from actionspath.content import (
    load_chapter,
    get_available_chapters,
    load_modules,
    get_chapter_titles,
    get_chapter_content_counts,
    get_all_chapter_content_counts,
    ChapterNotFoundError,
    ChapterValidationError,
    render_compact_breadcrumb,
    render_concept,
    render_chapter_header,
    render_navigation_help,
    render_progress_bar,
    render_command_practice,
    render_main_menu,
    render_continue_prompt,
    render_env_check,
    render_section_transition,
    render_chapter_complete,
    render_next_chapter_prompt,
    render_command_output,
    render_hint,
    render_command_prompt,
    render_scenario,
    render_scenario_debrief,
    render_scenario_tools,
    render_scenario_deployed,
    render_scenario_hint,
    render_scenario_navigation_help,
    render_scenario_result,
    render_quiz_header,
    render_quiz_question,
    render_quiz_input_prompt,
    render_quiz_result,
    render_quiz_summary,
    render_quiz_takeaways,
    render_quiz_navigation_help,
    render_course_progress,
    priority_label,
    render_chapter_progress,
    # Gamification
    render_player_status,
    render_level_up_celebration,
    render_streak_milestone,
    # Hands-on mode
    render_hands_on_choice,
    render_hands_on_skip_message,
    render_hands_on_toggle_menu,
)
from actionspath.utils import (
    get_current_concept,
    save_progress,
    clear_progress,
    get_active_session,
    set_active_session,
    clear_active_session,
    get_chapter_section,
    mark_section_completed,
    save_scenario_state,
    load_scenario_state,
    resolve_scenario_state,
    clear_scenario_state,
    seed_section_points,
    record_section_points,
    save_quiz_state,
    load_quiz_state,
    clear_quiz_state,
    save_section_result,
    record_scenario_attempt,
    load_progress,
    get_chapter_learning_status,
    save_practice_state,
    load_practice_state,
    clear_practice_state,
    get_due_review_count,
    get_later_recall_count,
    get_first_try_summary,
    get_error_bank_questions,
    record_review_success,
    get_course_progress,
    get_chapter_progress,
    estimate_course_time_remaining,
    estimate_chapter_time_remaining,
    # Gamification
    get_gamification_status,
    update_gamification_data,
    record_activity,
    # Auto-update
    check_and_update,
    should_check_for_updates,
)
from actionspath.cicd import (
    WorkspaceManager,
    run_doctor as cicd_run_doctor,
    render_doctor_report,
    validate_from_spec,
    execute_command,
    validate_output,
    validate_practice_attempt,
)
from actionspath.scenarios import create_scenario_engine
from actionspath.quiz import QuizEngine
from actionspath.utils.progress import UnsupportedProgressVersion
from actionspath.config import (
    get_config_status,
    set_gemini_api_key,
    clear_gemini_api_key,
    is_gemini_configured,
    get_hands_on_mode,
    set_hands_on_mode,
    is_hands_on_configured,
)
from actionspath.ai import GeminiClient, GEMINI_AVAILABLE


def has_yaml_content(manifest: str) -> bool:
    """Check if manifest has actual YAML content (not just comments).

    Args:
        manifest: YAML manifest string.

    Returns:
        True if manifest has real content to deploy.
    """
    if not manifest:
        return False
    # Filter out empty lines and comments
    lines = [line.strip() for line in manifest.split("\n")]
    content_lines = [line for line in lines if line and not line.startswith("#")]
    return len(content_lines) > 0


def get_next_chapter(current: int) -> int | None:
    """Get the next chapter number after current."""
    chapters = get_available_chapters()
    try:
        idx = chapters.index(current)
        if idx < len(chapters) - 1:
            return chapters[idx + 1]
    except ValueError:
        pass
    return None


def get_previous_chapter(current: int) -> int | None:
    """Get the previous chapter number before current."""
    chapters = get_available_chapters()
    try:
        idx = chapters.index(current)
        if idx > 0:
            return chapters[idx - 1]
    except ValueError:
        pass
    return None


def get_chapter_titles() -> dict[int, str]:
    """Get a map of chapter numbers to titles."""
    titles = {}
    for num in get_available_chapters():
        try:
            chapter_data = load_chapter(num)
            titles[num] = chapter_data["chapter"]["title"]
        except (ChapterNotFoundError, ChapterValidationError):
            titles[num] = f"Chapter {num}"
    return titles


app = typer.Typer(
    name="actionspath",
    help="Interactive CLI application for learning CI/CD and GitHub Actions",
    add_completion=False,
    invoke_without_command=True,
)


def get_user_input() -> str:
    """Get single character input from user."""
    try:
        user_input = input("> ").strip().lower()
        return user_input[0] if user_input else ""
    except (EOFError, KeyboardInterrupt):
        return "q"


_recent_commands: list[str] = []


def _read_command_prompt(message: str, history: InMemoryHistory) -> str:
    """Edit a command on the available terminal; preserve piped input fallback."""
    if any(stream is not None and stream.isatty()
           for stream in (sys.stdin, sys.stdout, sys.stderr)):
        return PromptSession(
            history=history,
            input=create_input(always_prefer_tty=True),
            output=create_output(always_prefer_tty=True),
        ).prompt(message)
    try:
        with open("/dev/tty", "r+", encoding="utf-8") as terminal:
            return PromptSession(
                history=history,
                input=create_input(stdin=terminal),
                output=create_output(stdout=terminal),
            ).prompt(message)
    except OSError:
        return input(message)


def get_command_input(preview_commands: list[str] | None = None) -> str:
    """Read an editable command; Up/Down cycles recent and suggested commands."""
    try:
        history = InMemoryHistory()
        for command in _recent_commands[-20:]:
            history.append_string(command)
        for command in reversed(preview_commands or []):
            if command and "\n" not in command:
                history.append_string(command)
        command = _read_command_prompt("$ ", history).strip()
        if command and command.lower() not in {
            "q", "quit", "s", "skip", "n", "next", "p", "prev", "previous",
            "h", "hint", "v", "verify", "?", "e", "edit", "d", "diff", "r", "reset",
            "task", "clear", "cls", "t", "tools",
        }:
            _recent_commands.append(command)
            del _recent_commands[:-20]
        return command
    except (EOFError, KeyboardInterrupt):
        return "q"


def _handle_share_prompt(level: int, level_name: str, console) -> None:
    """Handle social sharing prompt after level-up celebration.

    Args:
        level: Level number reached.
        level_name: Name of the level.
        console: Rich console instance.
    """
    from actionspath.gamification.sharing import (
        open_twitter_share,
        open_linkedin_share,
        open_instagram_share,
    )

    while True:
        user_input = get_user_input()
        if user_input == "x":
            if open_twitter_share(level_name, level):
                console.print("[success]Opening X (Twitter)...[/success]")
            else:
                console.print("[error]Could not open browser[/error]")
            break
        elif user_input == "l":
            if open_linkedin_share(level_name, level):
                console.print("[success]Opening LinkedIn...[/success]")
            else:
                console.print("[error]Could not open browser[/error]")
            break
        elif user_input == "i":
            if open_instagram_share(level_name, level):
                console.print("[success]Message copied! Opening Instagram...[/success]")
            else:
                console.print("[warning]Opening Instagram (clipboard may not have copied)[/warning]")
            break
        elif user_input == "" or user_input == "\n":
            # Enter pressed, continue without sharing
            break


def _handle_streak_share_prompt(streak_days: int, console) -> None:
    """Handle social sharing prompt after streak milestone celebration.

    Args:
        streak_days: Number of days in the streak.
        console: Rich console instance.
    """
    from actionspath.gamification.sharing import (
        open_twitter_streak_share,
        open_linkedin_streak_share,
        open_instagram_streak_share,
    )

    while True:
        user_input = get_user_input()
        if user_input == "x":
            if open_twitter_streak_share(streak_days):
                console.print("[success]Opening X (Twitter)...[/success]")
            else:
                console.print("[error]Could not open browser[/error]")
            break
        elif user_input == "l":
            if open_linkedin_streak_share(streak_days):
                console.print("[success]Opening LinkedIn...[/success]")
            else:
                console.print("[error]Could not open browser[/error]")
            break
        elif user_input == "i":
            if open_instagram_streak_share(streak_days):
                console.print("[success]Message copied! Opening Instagram...[/success]")
            else:
                console.print("[warning]Opening Instagram (clipboard may not have copied)[/warning]")
            break
        elif user_input == "" or user_input == "\n":
            # Enter pressed, continue without sharing
            break


def _perform_silent_update() -> None:
    """Perform silent update check and display brief message if updated."""
    console = get_console()

    try:
        result = check_and_update()

        if result.updated:
            console.print(
                f"[success]Updated to v{result.remote_version}[/success]",
                highlight=False,
            )
        elif result.update_available and not result.updated:
            # Update available but failed
            console.print(
                f"[warning]Update available (v{result.remote_version}) "
                f"but failed: {result.error}[/warning]",
                highlight=False,
            )
        # If no update or check failed, remain silent

    except Exception:
        # Silently ignore any unexpected errors during update
        # The app should still work even if update check fails
        pass


def show_main_menu() -> tuple[str, int | None]:
    """Display main menu and get user selection.

    Returns:
        Tuple of (action, chapter_num):
        - ("start", chapter) - Start a chapter
        - ("continue", chapter) - Continue active session
        - ("browse", None) - Browse chapters
        - ("doctor", None) - Check environment
        - ("quit", None) - Exit
    """
    console = get_console()

    while True:
        clear_screen()
        print_banner()

        chapters = get_available_chapters()
        session = get_active_session()
        chapter_titles = get_chapter_titles()

        # Show course progress bar (30 core curriculum chapters)
        course_chapters = [c for c in chapters if c > 0]
        total_chapters = len(course_chapters)
        if total_chapters > 0:
            course_progress = get_course_progress(total_chapters)
            all_content = get_all_chapter_content_counts()
            time_remaining = estimate_course_time_remaining(all_content)
            render_course_progress(
                course_progress["completed_chapters"],
                course_progress["total_chapters"],
                time_remaining,
                console,
            )
            console.print()

        # Show player gamification status
        gamification = get_gamification_status()
        render_player_status(
            total_score=gamification["total_score"],
            level=gamification["current_level"],
            level_name=gamification["level_name"],
            progress_to_next=gamification["progress_to_next"],
            streak_current=gamification["streak"].get("current", 0),
            streak_longest=gamification["streak"].get("longest", 0),
            console=console,
        )
        console.print()

        # Get hands-on mode status
        hands_on_mode = get_hands_on_mode()

        records = load_progress().get("chapters", {})
        course_chapters = [c for c in chapters if c > 0]
        start_chapter = next(
            (ch for ch in course_chapters if records.get(str(ch), {}).get("section") != "completed"),
            course_chapters[0] if course_chapters else (chapters[0] if chapters else None),
        )
        try:
            from actionspath.content.chapter_recall import due_items
            due_recall = len(due_items())
        except Exception:
            due_recall = 0
        render_main_menu(
            chapters, session, chapter_titles, hands_on_mode, console,
            due_recall=due_recall, start_chapter=start_chapter,
        )
        console.print()

        while True:
            user_input = get_user_input()
            if user_input == "":
                break
            if user_input == "c" and session:
                return ("continue", session["chapter"])
            elif user_input == "0" and 0 in chapters:
                return ("start", 0)
            elif user_input == "s" and chapters:
                return ("start", start_chapter if start_chapter in chapters else chapters[0])
            elif user_input == "b":
                return ("browse", None)
            elif user_input == "v":
                return ("review", None)
            elif user_input == "k":
                return ("chapter_recall", None)
            elif user_input == "h":
                return ("configure_hands_on", None)
            elif user_input == "e":
                return ("doctor", None)
            elif user_input == "a":
                return ("configure_ai", None)
            elif user_input == "r":
                return ("reset", None)
            elif user_input == "q":
                return ("quit", None)
            elif user_input:
                console.print("[hint]Choose a menu key shown above.[/hint]")


def prompt_continue_session(session: dict) -> bool:
    """Prompt user to continue active session.

    Returns:
        True if user wants to continue, False for menu.
    """
    console = get_console()
    clear_screen()
    print_banner()

    chapter_titles = get_chapter_titles()
    title = chapter_titles.get(session["chapter"], f"Chapter {session['chapter']}")

    render_continue_prompt(session["chapter"], session["section"], title, console)
    console.print()

    user_input = get_user_input()
    return user_input == "y"


def prompt_chapter_resume_or_restart(chapter_num: int, saved_section: str, console=None) -> str:
    """Prompt user when starting a chapter with saved progress.

    Returns:
        "resume" to continue at saved_section
        "restart" to clear progress and start at "concepts"
        "menu" to select a section
        "quit" to exit
    """
    clear_screen()
    if console is None:
        console = get_console()

    section_names = {
        "concepts": "Concepts & Architecture",
        "practice": "Command Practice",
        "scenarios": "Debugging Scenarios",
        "quiz": "Active Recall Quiz",
        "completed": "Chapter Completed",
    }
    pretty_section = section_names.get(saved_section, saved_section.title())

    panel = Panel(
        Text.assemble(
            ("Saved progress found at: ", "dim"),
            (pretty_section, "bold yellow"),
            ("\n\n", ""),
            ("  [Enter] ", "bold cyan"), ("Resume where you left off\n", ""),
            ("  [r]     ", "bold cyan"), ("Restart chapter from the beginning (Concept 1)\n", ""),
            ("  [m]     ", "bold cyan"), ("Jump to a specific section\n", ""),
            ("  [b]     ", "bold cyan"), ("Back / Cancel", "dim"),
        ),
        title=f"[bold cyan]Chapter {chapter_num} Progress[/bold cyan]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)

    try:
        raw_choice = input("> ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return "quit"

    if raw_choice in ("r", "restart", "reset"):
        return "restart"
    elif raw_choice in ("m", "menu", "select"):
        return "menu"
    elif raw_choice in ("b", "back", "q", "quit"):
        return "quit"
    return "resume"


def prompt_section_select(console=None) -> str:
    """Prompt user to select a chapter section."""
    if console is None:
        console = get_console()

    panel = Panel(
        Text.assemble(
            ("Select section to launch:\n\n", "dim"),
            ("  [1] ", "bold cyan"), ("Concepts & Architecture\n", ""),
            ("  [2] ", "bold cyan"), ("Command Practice\n", ""),
            ("  [3] ", "bold cyan"), ("Debugging Scenarios\n", ""),
            ("  [4] ", "bold cyan"), ("Active Recall Quiz\n", ""),
            ("  [b] ", "bold cyan"), ("Back to Concepts", "dim"),
        ),
        title="[bold cyan]Chapter Sections[/bold cyan]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)
    try:
        choice = input("> ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return "concepts"

    mapping = {"1": "concepts", "2": "practice", "3": "scenarios", "4": "quiz"}
    return mapping.get(choice, "concepts")


def check_environment_interactive() -> bool:
    """Check CI/CD environment with inline retry option.

    Returns:
        True if environment is ready, False if user chose to skip.
    """
    console = get_console()

    while True:
        report = cicd_run_doctor()

        # Check if environment is ready
        if report.is_ready:
            return True

        clear_screen()
        print_banner()
        render_doctor_report(report, console=console)

        console.print()
        console.print("[hint]\\[Enter] Retry  \\[s] Skip hands-on[/hint]")

        try:
            choice = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return False

        if choice == "s":
            return False
        # Otherwise retry


# Backward compatibility alias


def interactive_concepts(
    chapter_num: int,
    concepts: list[dict],
    chapter_meta: dict,
    start_from_last: bool = False,
) -> str:
    """Run interactive concept navigation.

    Args:
        chapter_num: The chapter number.
        concepts: List of concept dictionaries.
        chapter_meta: Chapter metadata dictionary.
        start_from_last: If True, start from the last concept.

    Returns:
        - "completed": User completed all concepts
        - "quit": User quit
        - "previous": User wants to go to previous chapter
    """
    console = get_console()
    total = len(concepts)

    # Load saved progress or start from last if requested
    if start_from_last:
        current_index = total - 1
    else:
        current_index = get_current_concept(chapter_num)

    # Ensure index is valid
    if current_index >= total:
        current_index = 0

    # Set active session
    set_active_session(chapter_num, "concepts")

    # Get content counts for time estimation
    content_counts = get_chapter_content_counts(chapter_num)

    while True:
        # Clear screen for clean display
        clear_screen()
        render_compact_breadcrumb(
            chapter_num=chapter_num,
            chapter_title=chapter_meta.get("title", ""),
            section="Concepts",
            current=current_index + 1,
            total=total,
            console=console,
        )

        # Render current concept (1-based for display)
        render_concept(concepts[current_index], current_index + 1, total, console)

        # Render progress bar
        render_progress_bar(current_index + 1, total, console)

        # Render navigation help
        render_navigation_help(current_index + 1, total, console)

        # Empty Enter redraws the screen; unknown keys re-prompt in place.
        while True:
            user_input = get_user_input()
            if user_input == "" or user_input in {"b", "n", "c", "p", "q", "r", "?"}:
                break
            if user_input:
                console.print("[hint]Use the keys shown above.[/hint]")

        if user_input in ("b", "back", "m", "menu"):
            save_progress(chapter_num, current_index)
            return "quit"

        if user_input == "n":
            if current_index < total - 1:
                current_index += 1
                save_progress(chapter_num, current_index)
            else:
                # Completed all concepts
                return "completed"

        elif user_input == "c":
            # Continue to practice (from last concept)
            if current_index == total - 1:
                return "completed"

        elif user_input == "p":
            if current_index > 0:
                current_index -= 1
                save_progress(chapter_num, current_index)
            else:
                # At first concept - offer to go to previous chapter
                prev_chapter = get_previous_chapter(chapter_num)
                if prev_chapter:
                    return "previous"

        elif user_input == "q":
            save_progress(chapter_num, current_index)
            return "quit"

        elif user_input == "r":
            # Reset progress (hidden command)
            current_index = 0
            save_progress(chapter_num, current_index)

        elif user_input == "?":
            # Ask AI a question about the current concept
            if not GEMINI_AVAILABLE:
                console.print()
                console.print("[warning]AI requires google-genai package.[/warning]")
                console.print("[hint]Install with: pip install google-genai[/hint]")
                console.print()
                console.print("[hint]Press Enter to continue...[/hint]")
                input()
                continue

            if not is_gemini_configured():
                if not prompt_gemini_setup():
                    continue

            console.print()
            console.print("[info]Ask your question about this concept:[/info]")
            question = input("> ").strip()
            if not question:
                continue

            console.print()
            console.print("[hint]Thinking...[/hint]")

            client = GeminiClient()
            concept = concepts[current_index]
            answer = client.answer_question(
                context_title=concept.get("title", ""),
                context_content=concept.get("content", ""),
                learner_question=question,
                section_type="concept",
            )

            console.print()
            if answer:
                console.print("[info]AI Answer:[/info]")
                console.print()
                console.print(f"   {escape(str(answer))}")
            else:
                console.print("[warning]Could not get an answer. Please try again.[/warning]")

            console.print()
            console.print("[hint]Press Enter to continue...[/hint]")
            input()


def get_practice_hint(practice: dict, result) -> str:
    """Get a hint for failed practice validation.

    Args:
        practice: The practice dictionary.
        result: The validation result.

    Returns:
        A hint string to help the user.
    """
    # Check for explicit hint in practice definition
    if "hint" in practice:
        return practice["hint"]

    command_hint = practice.get("command_hint", "")
    if command_hint == "which aws" and not result.success:
        return "AWS CLI is unavailable here. Install it to run this check, or skip this practice and continue the lesson."
    if command_hint == "which act" and not result.success:
        return "act is unavailable here. Install it to run this check, or skip this practice and continue the lesson."

    # Generate basic hints based on validation result
    validation = practice.get("validation", {})
    expected = validation.get("expected_contains", "")
    output = result.output.lower() if result.output else ""

    if "connection refused" in output:
        return "The command could not connect to its service. Check that the required tool or service is running."

    if "not found" in output and "command" in output:
        return "The command was not found. Check the tool name and run 'actionspath doctor'."

    if "unable to connect" in output:
        return "Cannot connect to the service. Check its address and whether it is running."

    if expected:
        return f"The output should contain '{expected}'. Check that you ran the correct command."

    # Placeholder for future LLM-based hints
    # TODO: Integrate Gemini API for intelligent hints
    return "Check the command and try again."


def prepare_practice_workspace(chapter_num: int, workspace_path) -> None:
    """Seed observable local state for command exercises that need it."""
    if chapter_num == 0:
        sample = workspace_path / "example.txt"
        if not sample.exists():
            sample.write_text("Local change for git status practice\n", encoding="utf-8")
    elif chapter_num == 3:
        sample = workspace_path / ".github/workflows/ci.yml"
        content = sample.read_text(encoding="utf-8")
        if content.startswith("name: CI\n"):
            sample.write_text(content.replace("name: CI\n", "name: CI Demo\n", 1), encoding="utf-8")
    elif chapter_num == 12:
        subprocess.run(["git", "tag", "v0.1.0"], cwd=workspace_path, capture_output=True, check=False)
    elif chapter_num == 14:
        sample = workspace_path / "services/payment/README.md"
        if not sample.exists():
            sample.parent.mkdir(parents=True, exist_ok=True)
            sample.write_text("Payment service baseline\n", encoding="utf-8")
            subprocess.run(["git", "add", "services/payment/README.md"], cwd=workspace_path, capture_output=True, check=False)
            subprocess.run(["git", "commit", "-m", "Add payment fixture"], cwd=workspace_path, capture_output=True, check=False)
            sample.write_text("Payment service change\n", encoding="utf-8")


def interactive_practice(
    chapter_num: int,
    practices: list[dict],
    chapter_meta: dict,
) -> str:
    """Run interactive command practice.

    Users type local commands, which run in the practice workspace.

    Args:
        chapter_num: The chapter number.
        practices: List of practice dictionaries.
        chapter_meta: Chapter metadata dictionary.

    Returns:
        - "completed": User completed all practices
        - "quit": User quit
    """
    console = get_console()
    total = len(practices)
    current_index = 0
    completed = set()
    total_points = 0
    attempts: dict[str, int] = {}
    hints_used: dict[str, int] = {}
    skipped: set[int] = set()
    command_history = []  # Track all commands for AI context
    prior = load_practice_state(chapter_num)
    if prior:
        current_index = min(max(0, prior.get("current_index", 0)), max(0, total - 1))
        completed = set(prior.get("completed", []))
        total_points = prior.get("total_points", 0)
        attempts = prior.get("attempts", {})
        hints_used = prior.get("hints", {})
        skipped = set(prior.get("skipped", []))
        if current_index in completed and len(completed | skipped) < total:
            current_index = next((i for i in range(total) if i not in completed), current_index)
        seed_section_points(chapter_num, "practice", total_points)

    def persist_practice(index: int | None = None) -> None:
        save_practice_state(chapter_num, current_index if index is None else index, completed,
                            total_points, attempts, hints_used, skipped)

    def finish_practice() -> str:
        all_completed = len(completed) == total
        console.print("\n[success]All practices completed![/success]" if all_completed else
                      "\n[success]Practice section finished![/success]")
        console.print(f"[points]Total: {total_points} points[/points]")

        if total_points > 0:
            new_points = record_section_points(chapter_num, "practice", total_points)
            gamification_result = update_gamification_data(new_points) if new_points else {}
            if gamification_result.get("level_up"):
                input("\nPress Enter to continue...")
                clear_screen()
                print_banner()
                level_up = gamification_result["level_up"]
                render_level_up_celebration(
                    level_up["level"], level_up["name"], level_up["total_score"], console,
                )
                _handle_share_prompt(level_up["level"], level_up["name"], console)

        clear_practice_state(chapter_num)
        return "passed" if all_completed else "skipped"

    # A saved final answer may have been completed before the section could advance.
    if prior and current_index in completed and len(completed | skipped) == total:
        return finish_practice()

    # Set active session
    set_active_session(chapter_num, "practice")

    # Decision-only chapters do not need a local command workspace.
    has_commands = any(practice.get("kind") != "decision" for practice in practices)
    workspace_path = None
    if has_commands:
        wm = WorkspaceManager()
        workspace_path = wm.create_workspace(
            chapter_id=chapter_num,
            name="practice",
            init_git=True,
            force_clean=False,
        )
        console.print("[dim]Commands run locally with your user permissions. This workspace is a directory, not a sandbox.[/dim]")
        prepare_practice_workspace(chapter_num, workspace_path)

    # Get content counts for time estimation
    content_counts = get_chapter_content_counts(chapter_num)

    while True:
        clear_screen()
        render_compact_breadcrumb(
            chapter_num=chapter_num,
            chapter_title=chapter_meta.get("title", ""),
            section="Practice",
            current=current_index + 1,
            total=total,
            console=console,
        )

        practice = practices[current_index]
        render_command_practice(practice, current_index + 1, total, console)

        # Show completion status
        console.print()
        status_parts = []
        if current_index in completed:
            status_parts.append("[success]✓ Completed[/success]")
        status_parts.append(f"[hint]{len(completed)}/{total} done[/hint]")
        if total_points > 0:
            status_parts.append(f"[points]{total_points} pts[/points]")
        console.print("  ".join(status_parts))

        # Show command prompt instead of navigation help
        hint = practice.get("command_hint", "")
        decision = practice.get("kind") == "decision"
        if decision:
            last_letter = chr(64 + len(practice["validation"]["options"]))
            previous = ", p previous" if current_index > 0 else ""
            console.print(f"[info]Enter A–{last_letter} (hint, solution{previous}, s skip, q quit):[/info]")
        else:
            console.print(f"[dim]📁 Workspace: {workspace_path}[/dim]")
            render_command_prompt(hint, console)

        # Empty Enter redraws the current screen.
        if decision:
            try:
                user_command = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                user_command = "q"
        else:
            user_command = get_command_input([hint] if hint else None)
        if not user_command:
            continue

        # Handle special inputs
        if user_command.lower() in (("q", "quit", "exit", "back") if decision else
                                    ("q", "quit", "exit", "b", "back")):
            persist_practice()
            console.print(f"\n[info]Progress: {len(completed)}/{total} practices completed.[/info]")
            return "quit"

        if user_command.lower() in ("s", "skip", "n", "next"):
            if current_index not in completed:
                skipped.add(current_index)
            if current_index < total - 1:
                current_index += 1
                persist_practice()
            else:
                # Last practice - allow completing section even with skips
                if len(completed) < total:
                    console.print(f"\n[hint]Skipping remaining practice(s). No points awarded for skipped items.[/hint]")
                    input("\nPress Enter...")
                persist_practice()
                return finish_practice()
            continue

        if user_command.lower() in ("p", "prev", "previous"):
            if current_index > 0:
                current_index -= 1
                persist_practice()
            continue

        if user_command.lower() == "hint":
            key = str(current_index)
            hints_used[key] = hints_used.get(key, 0) + 1
            if hints_used[key] == 1:
                clue = practice.get("hint") or f"Focus on the task: {practice.get('title', '')}."
            elif decision:
                clue = practice.get("hint") or "Compare what each choice would do to the workflow."
            else:
                clue = f"Try the {practice.get('validation', {}).get('command', '').split(' ')[0]} command family. Type 'solution' for an example."
            console.print(f"[hint]{escape(str(clue))}[/hint]")
            persist_practice()
            input("Press Enter to continue...")
            continue
        if user_command.lower() == "solution":
            key = str(current_index)
            hints_used[key] = hints_used.get(key, 0) + 1
            if decision:
                spec = practice["validation"]
                letter = chr(65 + spec["options"].index(spec["correct"]))
                console.print(Text(f"Answer: {letter}. {spec['explanation']}", style="hint"))
            else:
                console.print(Text(f"Example command: {practice.get('command_hint', '')}", style="hint"))
            persist_practice()
            input("Press Enter to continue...")
            continue
        if user_command == "?":
            # Ask AI a question about the current practice
            if not GEMINI_AVAILABLE:
                console.print()
                console.print("[warning]AI requires google-genai package.[/warning]")
                console.print("[hint]Install with: pip install google-genai[/hint]")
                console.print()
                console.print("[hint]Press Enter to continue...[/hint]")
                input()
                continue

            if not is_gemini_configured():
                if not prompt_gemini_setup():
                    continue

            console.print()
            console.print("[info]Ask your question about this practice:[/info]")
            question = input("> ").strip()
            if not question:
                continue

            console.print()
            console.print("[hint]Thinking...[/hint]")

            # Build context including command history
            context = practice.get("instructions", "")

            # Include the command hint so AI knows what command is being taught
            cmd_hint = practice.get("command_hint", "")
            if cmd_hint:
                context += f"\n\nCommand being taught: {cmd_hint}"

            if command_history:
                context += "\n\nCommand history (most recent last):"
                # Show last 5 commands to keep context manageable
                for entry in command_history[-5:]:
                    status = "✓" if entry["success"] else "✗"
                    context += f"\n{status} $ {entry['command']}"
                    if entry["output"]:
                        context += f"\n   Output: {entry['output'][:200]}"

            client = GeminiClient()
            answer = client.answer_question(
                context_title=practice.get("title", ""),
                context_content=context,
                learner_question=question,
                section_type="practice",
            )

            console.print()
            if answer:
                console.print("[info]AI Answer:[/info]")
                console.print()
                console.print(f"   {escape(str(answer))}")
            else:
                console.print("[warning]Could not get an answer. Please try again.[/warning]")

            console.print()
            console.print("[hint]Press Enter to continue...[/hint]")
            input()
            continue

        # Already completed - just show message
        if current_index in completed:
            console.print("\n[hint]Already completed! Type 's' or 'n' to continue.[/hint]")
            input("Press Enter...")
            continue

        from actionspath.cicd.validator import (
            ValidationResult, is_reviewed_practice_command, validate_practice_decision,
        )
        validation_spec = practice.get("validation", {})
        if decision:
            correct = validate_practice_decision(user_command, validation_spec)
            result = ValidationResult(success=correct, message="Choose the decision that fits the evidence.")
        else:
            # Reject unrelated or compound learner input before invoking the shell.
            if not is_reviewed_practice_command(user_command, validation_spec, hint):
                console.print("[warning]This practice runs only the shown command or a supported simple alternative.[/warning]")
                console.print("[hint]Use the scenario editor to change workflow files.[/hint]")
                input("Press Enter to continue...")
                continue
            result = execute_command(user_command, cwd=workspace_path)
            correct = validate_practice_attempt(user_command, result, validation_spec)
        key = str(current_index)
        attempts[key] = attempts.get(key, 0) + 1
        persist_practice()
        if not decision:
            command_history.append({
                "command": user_command,
                "output": result.output[:300] if result.output else "",
                "success": result.success,
            })

        # Display command output
        console.print()
        if not decision:
            render_command_output(result.output, console)

        # Validate the output
        expected_contains = validation_spec.get("expected_contains", "")

        if correct:
            # Success!
            points = practice.get("points", 0)
            if decision and (attempts.get(key, 0) != 1 or hints_used.get(key, 0)):
                points = 0
            console.print()
            console.print("[success]✓ Correct![/success]" if decision else
                          "[success]✓ Correct! Output matches expected criteria.[/success]")
            if decision:
                console.print(Text(str(validation_spec['explanation']), style="info"))
            if points > 0:
                console.print(f"[points]+{points} points earned![/points]")

            completed.add(current_index)
            skipped.discard(current_index)
            total_points += points
            persist_practice(current_index + 1 if current_index < total - 1 else current_index)

            if current_index < total - 1:
                current_index += 1
            else:
                return finish_practice()
        else:
            # Failed - show error and hint
            console.print()
            if decision:
                console.print("[error]✗ That choice does not fit the evidence.[/error]")
                if practice.get("hint"):
                    console.print(Text(str(practice['hint']), style="hint"))
            elif not result.success:
                console.print(f"[error]✗ {escape(str(result.message))}[/error]")
            elif expected_contains:
                console.print(f"[error]✗ Output doesn't contain '{escape(str(expected_contains))}'[/error]")
            else:
                console.print("[error]✗ Command output doesn't match expected criteria.[/error]")

            # Show hint
            if not decision:
                hint_text = get_practice_hint(practice, result)
                render_hint(hint_text, console)

            console.print()
            console.print("[hint]Press Enter to try again...[/hint]")
            input()


def prompt_gemini_setup() -> bool:
    """Prompt user to set up Gemini API key.

    Returns:
        True if key was configured successfully.
    """
    console = get_console()

    console.print()
    console.print("[info]AI Assistant Setup[/info]")
    console.print()
    console.print("[hint]AI hints are optional. Check Google's current API terms and limits before creating a key.[/hint]")
    console.print()
    console.print("[info]How to create an API key:[/info]")
    console.print()
    console.print("  1. Go to: [link]https://aistudio.google.com/app/apikey[/link]")
    console.print("  2. Sign in with your Google account")
    console.print("  3. Click 'Create API Key' → Select any project")
    console.print("  4. Copy the generated key")
    console.print()
    console.print("[hint]Paste your API key here (or 'q' to skip):[/hint]")

    try:
        api_key = input("> ").strip()
    except (EOFError, KeyboardInterrupt):
        return False

    if api_key.lower() == "q" or not api_key:
        console.print("[hint]Skipped. You can set up later with 'actionspath config --set-key'[/hint]")
        return False

    # Validate the key
    console.print()
    console.print("[hint]Validating API key...[/hint]")

    client = GeminiClient(api_key=api_key)
    success, message = client.validate_api_key()

    if success:
        set_gemini_api_key(api_key)
        console.print("[success]✓ API key saved successfully![/success]")
        console.print("[hint]AI hints are now available during scenarios.[/hint]")
        input("\nPress Enter to continue...")
        return True
    else:
        console.print(f"[error]✗ {escape(str(message))}[/error]")
        console.print("[hint]Please check your API key and try again.[/hint]")
        input("\nPress Enter to continue...")
        return False


def interactive_scenarios(
    chapter_num: int,
    scenarios: list[dict],
    chapter_meta: dict,
    review_only: bool = False,
) -> str:
    """Run interactive debugging scenarios.

    Users inspect and repair broken GitHub Actions workflows.

    Args:
        chapter_num: The chapter number.
        scenarios: List of scenario dictionaries.
        chapter_meta: Chapter metadata dictionary.

    Returns:
        - "completed": All scenarios completed or skipped
        - "quit": User quit
    """
    console = get_console()
    total = len(scenarios)
    current_index = 0
    completed = set()
    total_points = 0

    scenario_ids = [str(scenario.get("id") or f"index:{i}") for i, scenario in enumerate(scenarios)]
    saved_state = None if review_only else load_scenario_state(chapter_num)
    chapter_progress = load_progress().get("chapters", {}).get(str(chapter_num), {})
    current_index, completed, skipped_ids, total_points, _ = resolve_scenario_state(
        saved_state, scenario_ids, chapter_progress.get("scenario_metrics", {})
    )
    if saved_state:
        seed_section_points(chapter_num, "scenarios", total_points)

    def persist_scenario(**kwargs) -> None:
        if not review_only:
            save_scenario_state(**kwargs, scenario_ids=scenario_ids, skipped_ids=skipped_ids)

    # Create scenario engine
    engine = create_scenario_engine(enable_ai=True)

    # Set active session
    if not review_only:
        set_active_session(chapter_num, "scenarios")

    # Get content counts for time estimation
    content_counts = get_chapter_content_counts(chapter_num)

    while current_index < total:
        clear_screen()
        render_compact_breadcrumb(
            chapter_num=chapter_num,
            chapter_title=chapter_meta.get("title", ""),
            section="Scenarios",
            current=current_index + 1,
            total=total,
            console=console,
        )

        scenario = scenarios[current_index]
        if review_only:
            scenario = {**scenario, "points": 0}
            console.print("[hint]Retry mode: leaving returns to the skipped list. Your chapter position and XP stay the same.[/hint]")

        # Check if already completed
        if current_index in completed:
            render_scenario(scenario, current_index + 1, total, console)
            console.print("\n[success]✓ Already completed[/success]")
            console.print()
            console.print("[hint]\\[n]ext  \\[q]uit[/hint]")
            nav = get_user_input()
            if nav == "n":
                current_index += 1
            elif nav == "q":
                engine.cleanup()
                return "quit"
            continue

        # Start scenario - show description
        render_scenario(scenario, current_index + 1, total, console)

        # Check if there's a manifest to deploy (not just comments)
        manifest = scenario.get("manifest", "")
        if manifest.strip():
            console.print()
            console.print("[warning]Setting up scenario workspace and broken workflow...[/warning]")

            deploy_result = engine.start_scenario({**scenario, "_chapter_num": chapter_num}, fresh=True)

            if not deploy_result.success:
                console.print(f"[error]Scenario setup failed: {escape(str(deploy_result.message))}[/error]")
                console.print("[hint]Press Enter to retry, or type q to leave and keep your place.[/hint]")
                try:
                    choice = input("> ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    choice = "q"
                if choice in {"q", "quit"}:
                    engine.cleanup()
                    return "quit"
                continue

            render_scenario_deployed(scenario, console)
        else:
            # No manifest - start without deployment
            engine.start_scenario({**scenario, "_chapter_num": chapter_num}, fresh=True)

        preview_commands: list[str] = []

        def show_task(redraw: bool = False) -> None:
            if redraw:
                clear_screen()
                render_compact_breadcrumb(
                    chapter_num=chapter_num,
                    chapter_title=chapter_meta.get("title", ""),
                    section="Scenarios",
                    current=current_index + 1,
                    total=total,
                    console=console,
                )
            render_scenario(scenario, current_index + 1, total, console)
            if engine.current_context and engine.current_context.workflow_path:
                console.print(f"[dim]Working file: {escape(str(engine.current_context.workflow_path))}[/dim]")

        # Show the scenario header and action toolbar once per screen.
        hints_used = engine.current_context.hint_manager.hints_used if engine.current_context else 0
        total_hints = len(scenario.get("hints", []))
        show_ai = bool(GEMINI_AVAILABLE and is_gemini_configured())
        console.print(f"\n[chapter]Scenario {current_index + 1}/{total}: {escape(str(scenario.get('title', 'Untitled')))}[/chapter]  [dim]task = description · clear = redraw[/dim]")
        render_scenario_navigation_help(
            current_index + 1, total, hints_used, total_hints, console, show_ai=show_ai
        )

        # Main scenario loop
        while True:
            hints_used = engine.current_context.hint_manager.hints_used if engine.current_context else 0
            user_input = get_command_input(preview_commands)
            if not user_input:
                show_task(redraw=True)
                continue

            if user_input.lower() == "task":
                show_task(redraw=True)
                continue
            if user_input.lower() in {"clear", "cls"}:
                show_task(redraw=True)
                continue
            if user_input.lower() in {"t", "tools"}:
                render_scenario_tools(scenario, console)
                continue

            # Handle navigation and editor keys
            if user_input.lower() in ("e", "edit"):
                if engine.current_context and engine.current_context.workflow_path:
                    console.print(f"[info]Opening {escape(str(engine.current_context.workflow_path.name))} in editor...[/info]")
                    time.sleep(0.3)
                    engine.open_in_editor()
                    console.print("\n[info]Editor closed. Auto-validating solution...[/info]")
                    result = engine.validate_solution()
                    record_scenario_attempt(
                        chapter_num, scenario["id"], passed=result.success,
                        hints_used=engine.current_context.hint_manager.hints_used,
                        ai_hints_used=engine.current_context.hint_manager.ai_hints_used,
                    )
                    if result.success:
                        points = engine.calculate_score()
                        render_scenario_result(
                            success=True,
                            message=f"You fixed it! {result.message}",
                            points=scenario.get("points", 0),
                            hints_used=hints_used,
                            hint_penalty=scenario.get("hint_penalty", 5),
                            console=console,
                        )
                        render_scenario_debrief(scenario, console)
                        completed.add(current_index)
                        skipped_ids.discard(scenario_ids[current_index])
                        total_points += points
                        engine.cleanup()
                        persist_scenario(
                            chapter=chapter_num,
                            current_index=current_index + 1,
                            completed=completed,
                            total_points=total_points,
                        )
                        console.print("\n[hint]Press Enter to continue...[/hint]")
                        input()
                        current_index += 1
                        break
                    else:
                        render_scenario_result(
                            success=False,
                            message=result.message or "Workflow still has syntax issues or unmet requirements.",
                            console=console,
                        )
                        console.print("[hint]Press \\[e] to re-open editor, or \\[d] to see current diff.[/hint]")
                else:
                    console.print("[warning]No workflow file found for this scenario.[/warning]")
                continue

            if user_input.lower() in ("r", "reset"):
                if engine.reset_workflow():
                    console.print("[success]✓ Workflow reset back to initial scenario template.[/success]")
                else:
                    console.print("[warning]Could not reset workflow template.[/warning]")
                continue

            if user_input.lower() in ("d", "diff"):
                diff_text = engine.get_diff()
                if diff_text:
                    console.print("\n[bold]Current Changes vs Starter Template:[/bold]")
                    from rich.syntax import Syntax
                    console.print(Syntax(diff_text, "diff", theme="monokai"))
                else:
                    console.print("[dim]No changes made yet compared to starting template.[/dim]")
                continue

            if user_input.lower() in ("q", "quit", "b", "back"):
                # Leaving an unfinished scenario does not save partial state;
                # it will restart fresh from the starter next time.
                engine.cleanup()
                return "quit"

            if user_input.lower() in ("s", "skip"):
                console.print("[warning]Skip this scenario? It will remain available to retry. [y/N][/warning]")
                try:
                    confirmed = input("> ").strip().lower() in {"y", "yes"}
                except (EOFError, KeyboardInterrupt):
                    confirmed = False
                if not confirmed:
                    continue
                record_scenario_attempt(
                    chapter_num, scenario["id"], skipped=True,
                    hints_used=engine.current_context.hint_manager.hints_used,
                    ai_hints_used=engine.current_context.hint_manager.ai_hints_used,
                )
                engine.skip_scenario()
                skipped_ids.add(scenario_ids[current_index])
                # Save state after skipping (no current_scenario)
                persist_scenario(
                    chapter=chapter_num,
                    current_index=current_index + 1,  # Move to next
                    completed=completed,
                    total_points=total_points,
                )
                current_index += 1
                break

            if user_input.lower() in ("v", "verify"):
                result = engine.validate_solution()
                record_scenario_attempt(
                    chapter_num, scenario["id"], passed=result.success,
                    hints_used=engine.current_context.hint_manager.hints_used,
                    ai_hints_used=engine.current_context.hint_manager.ai_hints_used,
                )
                if result.success:
                    # Success!
                    points = engine.calculate_score()
                    render_scenario_result(
                        success=True,
                        message="You fixed it!",
                        points=scenario.get("points", 0),
                        hints_used=hints_used,
                        hint_penalty=scenario.get("hint_penalty", 5),
                        console=console,
                    )
                    render_scenario_debrief(scenario, console)
                    completed.add(current_index)
                    skipped_ids.discard(scenario_ids[current_index])
                    total_points += points
                    engine.cleanup()

                    # Save state after completing scenario (no current_scenario)
                    persist_scenario(
                        chapter=chapter_num,
                        current_index=current_index + 1,  # Move to next
                        completed=completed,
                        total_points=total_points,
                    )

                    console.print("\n[hint]Press Enter to continue...[/hint]")
                    input()
                    current_index += 1
                    break
                else:
                    render_scenario_result(
                        success=False,
                        message=result.message or "Not fixed yet. Keep investigating!",
                        console=console,
                    )
                continue

            if user_input.lower() in ("h", "hint"):
                hint = engine.get_hint()
                if hint:
                    render_scenario_hint(
                        hint["text"],
                        hint["number"],
                        hint["total"],
                        hint["penalty"],
                        console,
                    )
                else:
                    console.print("[warning]No more hints available![/warning]")
                continue

            if user_input.lower() in ("a", "ai", "?"):
                # AI hint
                if not GEMINI_AVAILABLE:
                    console.print("[warning]AI hints require google-genai package.[/warning]")
                    console.print("[hint]Install: pip install google-genai[/hint]")
                    continue

                if not is_gemini_configured():
                    # Prompt for API key setup
                    prompt_gemini_setup()
                    continue

                console.print("[hint]Getting AI hint...[/hint]")
                ai_hint = engine.get_ai_hint()
                if ai_hint:
                    console.print()
                    console.print(f"[info]AI Hint:[/info] {escape(str(ai_hint.hint_text))}")
                    if ai_hint.suggested_commands:
                        preview_commands = ai_hint.suggested_commands[:3]
                        console.print()
                        console.print("[hint]Try these commands:[/hint]")
                        for cmd in ai_hint.suggested_commands[:3]:
                            console.print(f"  [success]$ {escape(str(cmd))}[/success]")
                else:
                    console.print("[warning]Could not get AI hint. Try again later.[/warning]")
                continue

            # Execute a local learner command
            if user_input:
                result = engine.execute_learner_command(user_input)
                render_command_output(result.output, console)
                if not result.success:
                    console.print(f"[error]{escape(str(result.message))}[/error]")

                # Unfinished scenario progress is intentionally not saved.

    # Section navigation and mastery are recorded by run_chapter.
    if not review_only and len(completed) == total:
        clear_scenario_state(chapter_num)

    console.print()
    console.print(f"[info]Scenarios solved: {len(completed)}/{total}[/info]")
    if total_points > 0 and not review_only:
        console.print(f"[points]Total: {total_points} points[/points]")

        # Update gamification
        new_points = record_section_points(chapter_num, "scenarios", total_points)
        gamification_result = update_gamification_data(new_points) if new_points else {}
        if gamification_result.get("level_up"):
            input("\nPress Enter to continue...")
            clear_screen()
            print_banner()
            level_up = gamification_result["level_up"]
            render_level_up_celebration(
                level_up["level"],
                level_up["name"],
                level_up["total_score"],
                console,
            )
            _handle_share_prompt(level_up["level"], level_up["name"], console)

    if not review_only:
        input("\nPress Enter to continue...")

    return "passed" if len(completed) == total else "skipped"


def retry_skipped_scenarios(chapter_num: int) -> None:
    """Retry skipped scenarios without advancing the chapter route."""
    console = get_console()
    chapter = load_chapter(chapter_num)
    scenarios = chapter.get("scenarios", [])
    chapter_meta = chapter.get("chapter", {})
    record = load_progress().get("chapters", {}).get(str(chapter_num), {})
    initial_metrics = record.get("scenario_metrics", {})
    untracked_replay = bool(record.get("scenarios_completed")) and not any(
        item.get("skipped") and not item.get("passed")
        for item in initial_metrics.values() if isinstance(item, dict)
    )
    while True:
        metrics = load_progress().get("chapters", {}).get(str(chapter_num), {}).get("scenario_metrics", {})
        tracked = [scenario for scenario in scenarios if (
            metrics.get(scenario.get("id"), {}).get("skipped")
            and not metrics.get(scenario.get("id"), {}).get("passed")
        )]
        skipped = scenarios if untracked_replay else tracked
        clear_screen()
        console.print(f"[info]Chapter {chapter_num}: {'revisit scenarios' if untracked_replay else 'skipped scenarios'}[/info]")
        if not skipped:
            console.print("[success]No skipped scenarios left.[/success]")
            input("\nPress Enter to return to chapters...")
            return
        if untracked_replay:
            console.print("[hint]No tracked skips. Choose any scenario to revisit.[/hint]")
        for index, scenario in enumerate(skipped, 1):
            console.print(f"  [info]\\[{index}][/info] {escape(str(scenario.get('title', scenario.get('id', 'Scenario'))))}")
        console.print("[hint]Choose a scenario, or q to return to chapters. Retries do not advance the lesson or award XP.[/hint]")
        try:
            choice = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return
        if choice in {"q", ""}:
            return
        if choice.isdigit() and 1 <= int(choice) <= len(skipped):
            result = interactive_scenarios(chapter_num, [skipped[int(choice) - 1]], chapter_meta, review_only=True)
            if result == "passed":
                latest = load_progress().get("chapters", {}).get(str(chapter_num), {}).get("scenario_metrics", {})
                if all(latest.get(item.get("id"), {}).get("passed") for item in scenarios):
                    save_section_result(chapter_num, "scenarios", "passed", total_items=len(scenarios),
                                        first_try_correct=sum(bool(item.get("first_try_passed")) for item in latest.values()),
                                        retries=sum(max(0, item.get("attempts", 0) - 1) for item in latest.values()),
                                        hints_used=sum(item.get("hints_used", 0) + item.get("ai_hints_used", 0)
                                                       for item in latest.values()), skipped_items=[])
        else:
            console.print("[warning]Choose a listed number.[/warning]")
            input("Press Enter...")


@dataclass(frozen=True)
class QuizRunOutcome:
    status: str
    score: int
    max_score: int


def interactive_quiz(
    chapter_num: int,
    quiz_data: dict,
    chapter_meta: dict,
) -> QuizRunOutcome:
    """Run interactive quiz with unlimited retries and AI help.

    Args:
        chapter_num: The chapter number.
        quiz_data: Quiz dictionary from chapter YAML.
        chapter_meta: Chapter metadata dictionary.

    Returns:
        Outcome with pass/fail/quit status and the earned and available points.
    """
    console = get_console()

    # Create quiz engine
    gemini = GeminiClient() if GEMINI_AVAILABLE and is_gemini_configured() else None
    engine = QuizEngine(chapter_num, quiz_data, gemini_client=gemini)

    # Reuse the exact question set selected for a saved session.
    saved_state = load_quiz_state(chapter_num)
    if saved_state and saved_state.get("question_keys"):
        if engine.prepare_questions(question_keys=saved_state["question_keys"]):
            engine.restore_state(saved_state)
        else:
            clear_quiz_state(chapter_num)
            engine.prepare_questions(error_bank_percent=20)
            console.print("[warning]Course questions changed; this quiz attempt starts again.[/warning]")
    else:
        if saved_state:
            clear_quiz_state(chapter_num)
            console.print("[warning]An older quiz attempt could not be restored safely and starts again.[/warning]")
        engine.prepare_questions(error_bank_percent=20)

    # Set active session
    set_active_session(chapter_num, "quiz")

    # Get content counts for time estimation
    content_counts = get_chapter_content_counts(chapter_num)

    # Quiz header
    total_questions = len(engine.questions)
    passing_score = engine.passing_score
    question_note = ""
    note_index = -1

    while not engine.is_complete():
        clear_screen()
        render_compact_breadcrumb(
            chapter_num=chapter_num,
            chapter_title=chapter_meta.get("title", ""),
            section="Quiz",
            current=engine.current_index + 1,
            total=total_questions,
            console=console,
        )

        # Get current question
        question = engine.get_current_question()
        if not question:
            break

        # Render question
        render_quiz_question(
            question,
            engine.current_index + 1,
            total_questions,
            console,
        )
        if question_note and note_index == engine.current_index:
            console.print()
            console.print(f"[hint]{escape(str(question_note))}[/hint]")

        # Show status
        console.print()
        status_parts = [
            f"[hint]Score: {engine.total_points} pts[/hint]",
        ]
        if engine.hints_used > 0:
            status_parts.append(f"[warning]AI Hints: {engine.hints_used} (-{engine.hints_used * engine.ai_hint_penalty} pts)[/warning]")
        console.print("  ".join(status_parts))

        # Navigation help and type-aware input prompt
        q_type = question.get("type", "multiple_choice")
        option_count = len(question.get("options", [])) if q_type == "multiple_choice" else 2
        render_quiz_navigation_help(console)
        render_quiz_input_prompt(
            q_type, console, option_count=option_count,
            has_evidence=bool(question.get("evidence_options")) if q_type == "log_diagnosis" else None,
        )

        # Stay on this screen for malformed input; empty Enter cleanly
        # redraws the current question in the outer loop.
        answer = None
        while answer is None:
            try:
                raw = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                raw = "q"
            lowered = raw.lower()

            if lowered in ("q", "quit", "exit"):
                state = engine.get_state_for_persistence()
                save_quiz_state(
                    chapter_num,
                    state["current_index"],
                    state["answers"],
                    state["total_points"],
                    state["hints_used"],
                    state["question_keys"],
                    state["wrong_attempts"],
                )
                console.print("\n[info]Quiz progress saved. Resume anytime.[/info]")
                return QuizRunOutcome("quit", engine.total_points, engine.max_points)

            if lowered in ("s", "skip"):
                engine.skip_question()
                console.print("\n[hint]Question skipped (0 points). Added to review list.[/hint]")
                input("\nPress Enter to continue...")
                question_note = ""
                note_index = -1
                break

            if raw == "?":
                if not GEMINI_AVAILABLE:
                    console.print()
                    console.print("[warning]AI hints require google-genai package.[/warning]")
                    console.print("[hint]Install: pip install google-genai[/hint]")
                    input("\nPress Enter to continue...")
                    break

                if not is_gemini_configured():
                    if not prompt_gemini_setup():
                        continue
                    engine.gemini = GeminiClient()

                console.print()
                console.print("[hint]Getting AI hint...[/hint]")
                hint = engine.get_ai_hint(question)
                if hint:
                    console.print()
                    console.print(f"[info]AI Hint (-{engine.ai_hint_penalty} pts):[/info]")
                    console.print()
                    console.print(f"   {escape(str(hint))}")
                    question_note = f"AI hint: {hint}"
                    note_index = engine.current_index
                else:
                    console.print("[warning]Could not get AI hint. Try again later.[/warning]")
                input("\nPress Enter to continue...")
                break

            if not raw:
                # Empty Enter: cleanly redraw the current question only.
                break

            issue = engine.validate_answer_format(question, raw)
            if issue:
                console.print(f"[warning]{escape(str(issue))}[/warning]")
                continue
            answer = raw

        if answer is None:
            continue

        # Check answer
        result = engine.check_answer(answer)
        console.print()
        render_quiz_result(
            result.correct,
            result.explanation,
            result.points_earned,
            console,
        )

        if not result.correct:
            # Wrong answer - can retry unlimited times
            # Record wrong answer to error bank (first wrong attempt only)
            if engine.current_index not in engine.answers:
                engine.record_wrong_answer(answer)

            clue = ""
            if engine.wrong_attempts.get(engine.current_index, 0) >= 2:
                clue = question.get("hint")
                if not clue:
                    source_chapter = question.get("_source_chapter", chapter_num)
                    try:
                        concepts = load_chapter(source_chapter).get("concepts", [])
                    except (ChapterNotFoundError, ChapterValidationError):
                        concepts = []
                    if concepts:
                        suggested = suggest_review_concept(question.get("question", ""), concepts)
                        clue = f"Revisit '{concepts[suggested].get('title', 'this concept')}' and connect it to the question."
                if clue:
                    console.print(f"[hint]Clue: {escape(str(clue))}[/hint]")

            console.print()
            console.print("[hint]Try again, press \\[?] for AI hint, or \\[s] to skip[/hint]")
            question_note = f"Clue: {clue}" if clue else result.explanation
            note_index = engine.current_index
            input("\nPress Enter to try again...")
        else:
            # Correct - move to next question
            input("\nPress Enter to continue...")
            engine.advance()
            question_note = ""
            note_index = -1

        # Save progress after each action
        state = engine.get_state_for_persistence()
        save_quiz_state(
            chapter_num,
            state["current_index"],
            state["answers"],
            state["total_points"],
            state["hints_used"],
            state["question_keys"],
            state["wrong_attempts"],
        )

    # Quiz complete
    clear_screen()
    print_banner()
    render_chapter_header(chapter_meta, console)

    summary = engine.get_summary()
    render_quiz_summary(
        score=summary["score"],
        max_score=summary["max_score"],
        correct_count=summary["correct"],
        total_questions=summary["total"],
        passed=summary["passed"],
        passing_score=passing_score,
        console=console,
    )
    render_quiz_takeaways(engine.questions, console)
    if not summary["passed"]:
        missed = [engine.questions[index].get("question", "") for index in sorted(engine.wrong_attempts)
                  if index < len(engine.questions)]
        if missed:
            console.print("[hint]Review these questions before retrying:[/hint]")
            for prompt in missed[:5]:
                console.print(f"  • {escape(str(prompt))}")

    # Show additional stats
    console.print()
    if summary["hints_used"] > 0:
        console.print(f"[hint]AI Hints used: {summary['hints_used']} (-{summary['hint_penalty_total']} pts)[/hint]")
    if summary["error_bank_questions"] > 0:
        console.print(f"[hint]Review questions included: {summary['error_bank_questions']}[/hint]")

    # Update gamification
    if summary["score"] > 0:
        gamification_result = update_gamification_data(summary["score"])
        if gamification_result.get("level_up"):
            input("\nPress Enter to continue...")
            clear_screen()
            print_banner()
            level_up = gamification_result["level_up"]
            render_level_up_celebration(
                level_up["level"],
                level_up["name"],
                level_up["total_score"],
                console,
            )
            _handle_share_prompt(level_up["level"], level_up["name"], console)
            clear_screen()
            print_banner()
            render_chapter_header(chapter_meta, console)
            render_quiz_summary(
                score=summary["score"], max_score=summary["max_score"],
                correct_count=summary["correct"], total_questions=summary["total"],
                passed=summary["passed"], passing_score=passing_score, console=console,
            )
            render_quiz_takeaways(engine.questions, console)

    save_section_result(chapter_num, "quiz", "passed" if summary["passed"] else "failed",
                        score=summary["score"], max_score=summary["max_score"],
                        percentage=summary["percentage"], total_items=summary["total"],
                        first_try_correct=summary.get("first_try_correct", 0),
                        wrong_attempts=summary["wrong_attempts"],
                        retried_questions=summary["retried_questions"],
                        skipped_questions=summary["skipped_questions"],
                        static_clues_shown=summary["static_clues_shown"],
                        hints_used=summary["hints_used"])
    # Clear quiz state
    clear_quiz_state(chapter_num)

    if summary["passed"]:
        input("\nPress Enter to continue to chapter completion...")
    return QuizRunOutcome("passed" if summary["passed"] else "failed",
                          summary["score"], summary["max_score"])


def run_chapter(chapter_num: int, start_section: str | None = None):
    """Run full chapter flow: concepts → practice → scenarios → quiz.

    Args:
        chapter_num: Chapter number to run.
        start_section: Where to start ("concepts" or "practice").
    """
    console = get_console()

    try:
        chapter_data = load_chapter(chapter_num)
    except ChapterNotFoundError as e:
        clear_screen()
        print_banner()
        console.print(f"[error]Error: {escape(str(e))}[/error]")
        input("\nPress Enter...")
        return
    except ChapterValidationError as e:
        clear_screen()
        print_banner()
        console.print(f"[error]Invalid chapter: {escape(str(e))}[/error]")
        input("\nPress Enter...")
        return

    # Determine starting section - check active session first
    if not start_section:
        session = get_active_session()
        if session and session.get("chapter") == chapter_num:
            saved_sec = session.get("section")
        else:
            saved_sec = get_chapter_section(chapter_num)

        if saved_sec and saved_sec != "concepts":
            choice = prompt_chapter_resume_or_restart(chapter_num, saved_sec, console)
            if choice == "restart":
                clear_progress(chapter_num)
                start_section = "concepts"
            elif choice == "menu":
                start_section = prompt_section_select(console)
            elif choice == "quit":
                return
            else:
                start_section = saved_sec
        else:
            start_section = saved_sec or "concepts"
    section = start_section
    start_from_last = False
    chapter_meta = chapter_data["chapter"]
    env_check_passed = False  # Track if environment check has already passed

    while True:
        if section in ("concepts", "practice", "scenarios", "quiz"):
            current_status = get_chapter_learning_status(chapter_num)["sections"].get(section, {}).get("status")
            if current_status not in ("passed", "in_progress"):
                save_section_result(chapter_num, section, "in_progress")
        if section == "concepts":
            result = interactive_concepts(
                chapter_num=chapter_num,
                concepts=chapter_data["concepts"],
                chapter_meta=chapter_meta,
                start_from_last=start_from_last,
            )

            if result == "quit":
                return
            elif result == "previous":
                prev_chapter = get_previous_chapter(chapter_num)
                if prev_chapter:
                    chapter_num = prev_chapter
                    chapter_data = load_chapter(chapter_num)
                    chapter_meta = chapter_data["chapter"]
                    start_from_last = True
                    section = "concepts"
                    continue
            elif result == "completed":
                # Transition to practice - first check environment
                clear_screen()
                print_banner()
                render_section_transition("concepts", "practice", chapter_meta, console)
                console.print()

                # Check local tool environment before proceeding to practice
                practices = chapter_data.get("command_practice", [])
                if any(p.get("kind") != "decision" for p in practices):
                    # Only check environment if there are practices
                    if not check_environment_interactive():
                        # User chose to skip practice - go to scenarios (which will route to quiz if skipped)
                        section = "scenarios"
                        continue
                    env_check_passed = True  # Mark that env check passed

                # Mark concepts completed ONLY after user commits to proceeding
                mark_section_completed(chapter_num, "concepts")
                save_section_result(chapter_num, "concepts", "passed")
                section = "practice"

        elif section == "practice":
            practices = chapter_data.get("command_practice", [])

            if not practices:
                # No practice, go to scenarios
                section = "scenarios"
                continue

            # Check if hands-on mode is disabled
            if not get_hands_on_mode():
                render_hands_on_skip_message("practice", console)
                console.print("[hint]Press Enter to continue...[/hint]")
                input()
                mark_section_completed(chapter_num, "practice")
                save_section_result(chapter_num, "practice", "skipped")
                section = "scenarios"
                continue

            # Check local tools (for direct `practice` command, skip if already checked)
            if not env_check_passed and any(p.get("kind") != "decision" for p in practices):
                if not check_environment_interactive():
                    # User skipped practice - go to scenarios
                    section = "scenarios"
                    continue
                env_check_passed = True

            result = interactive_practice(
                chapter_num=chapter_num,
                practices=practices,
                chapter_meta=chapter_meta,
            )

            if result == "quit":
                return
            elif result in ("passed", "skipped"):
                mark_section_completed(chapter_num, "practice")
                practice_record = load_practice_state(chapter_num) or load_progress().get("chapters", {}).get(str(chapter_num), {}).get("practice_history", {})
                attempts = practice_record.get("attempts", {})
                completed_items = practice_record.get("completed", [])
                save_section_result(chapter_num, "practice", result,
                                    total_items=len(practices),
                                    first_try_correct=sum(attempts.get(str(i), 0) == 1 for i in completed_items),
                                    retries=sum(max(0, count - 1) for count in attempts.values()),
                                    hints_used=sum(practice_record.get("hints", {}).values()),
                                    skipped_items=practice_record.get("skipped", []))
                section = "scenarios"

        elif section == "scenarios":
            scenarios = chapter_data.get("scenarios", [])

            if not scenarios:
                # No scenarios, go to quiz
                section = "quiz"
                continue

            # Check if hands-on mode is disabled
            if not get_hands_on_mode():
                clear_screen()
                print_banner()
                render_hands_on_skip_message("scenarios", console)
                console.print("[hint]Press Enter to continue...[/hint]")
                input()
                mark_section_completed(chapter_num, "scenarios")
                save_section_result(chapter_num, "scenarios", "skipped")
                section = "quiz"
                continue

            # Transition to scenarios
            clear_screen()
            print_banner()
            render_section_transition("practice", "scenarios", chapter_meta, console)
            console.print()

            # Check local tools before scenarios
            if not check_environment_interactive():
                # User skipped scenarios - go to quiz
                section = "quiz"
                continue

            result = interactive_scenarios(
                chapter_num=chapter_num,
                scenarios=scenarios,
                chapter_meta=chapter_meta,
            )

            if result == "quit":
                return
            elif result in ("passed", "skipped"):
                mark_section_completed(chapter_num, "scenarios")
                metrics = load_progress().get("chapters", {}).get(str(chapter_num), {}).get("scenario_metrics", {})
                save_section_result(
                    chapter_num, "scenarios", result,
                    total_items=len(scenarios),
                    first_try_correct=sum(bool(item.get("first_try_passed")) for item in metrics.values()),
                    retries=sum(max(0, item.get("attempts", 0) - 1) for item in metrics.values()),
                    hints_used=sum(item.get("hints_used", 0) + item.get("ai_hints_used", 0) for item in metrics.values()),
                    skipped_items=[item_id for item_id, item in metrics.items() if item.get("skipped")],
                )
                section = "quiz"

        elif section == "quiz":
            quiz_data = chapter_data.get("quiz", {})

            if not quiz_data or not quiz_data.get("questions"):
                # No quiz, go directly to completed
                mark_section_completed(chapter_num, "quiz")
                section = "completed"
                continue

            # Transition to quiz
            clear_screen()
            print_banner()
            render_section_transition("scenarios", "quiz", chapter_meta, console)
            console.print()
            console.print("[hint]Press Enter to start the quiz...[/hint]")
            input()

            result = interactive_quiz(
                chapter_num=chapter_num,
                quiz_data=quiz_data,
                chapter_meta=chapter_meta,
            )

            if result.status == "quit":
                return
            elif result.status == "failed":
                while True:
                    console.print("\n[hint][r] retry quiz  [s] restart chapter from scratch  [q] menu[/hint]")
                    choice = get_user_input()
                    if choice == "r":
                        break
                    if choice == "s":
                        clear_progress(chapter_num)
                        section = "concepts"
                        start_from_last = False
                        env_check_passed = False
                        break
                    if choice in {"q", ""}:
                        return
                continue
            elif result.status == "passed":
                mark_section_completed(chapter_num, "quiz")
                section = "completed"

        elif section == "completed":
            # Show chapter completion
            clear_screen()
            print_banner()
            render_chapter_complete(chapter_meta, mastered=get_chapter_learning_status(chapter_num)["mastered"], console=console)

            module_end = {5: 1, 10: 2, 15: 3, 20: 4, 25: 5, 30: 6}
            recall_module = module_end.get(chapter_num)
            if recall_module:
                console.print(f"[hint]Optional: build a workflow from memory for Module {recall_module}. Type 'recall' here or run actionspath recall {recall_module} later.[/hint]")

            # Check for next chapter
            next_chapter = get_next_chapter(chapter_num)
            if next_chapter:
                try:
                    next_data = load_chapter(next_chapter)
                    next_title = next_data["chapter"]["title"]
                except (ChapterNotFoundError, ChapterValidationError):
                    next_title = f"Chapter {next_chapter}"

                render_next_chapter_prompt(next_chapter, next_title, console)
                console.print()

                try:
                    user_input = input("> ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    user_input = "q"

                if user_input == "recall" and recall_module:
                    from actionspath.cicd.recall import run_recall
                    run_recall(recall_module)
                    continue

                if user_input == "n":
                    chapter_num = next_chapter
                    chapter_data = load_chapter(chapter_num)
                    chapter_meta = chapter_data["chapter"]
                    section = "concepts"
                    start_from_last = False
                    set_active_session(next_chapter, "concepts")
                    continue
                elif user_input == "m":
                    set_active_session(next_chapter, "concepts")
                    return  # Return to menu
                else:
                    set_active_session(next_chapter, "concepts")
                    return  # Quit
            else:
                # All chapters complete
                console.print()
                console.print("[success]Congratulations![/success]")
                console.print("[success]You've completed all available chapters![/success]")
                console.print()
                console.print("[hint]Type 'recall' for the optional Module 6 exercise, or press Enter to return.[/hint]")
                if input("> ").strip().lower() == "recall":
                    from actionspath.cicd.recall import run_recall
                    run_recall(6)
                clear_active_session()
                return


def suggest_review_concept(question: str, concepts: list[dict]) -> int:
    """Choose a likely related concept from its title and key points."""
    words = set(re.findall(r"[a-z][a-z0-9_-]{2,}", question.lower()))
    ignored = {"what", "which", "where", "when", "does", "from", "with", "this", "that", "will", "into", "the", "and", "for", "are", "not", "how", "why"}
    words -= ignored
    scores = []
    for concept in concepts:
        title = set(re.findall(r"[a-z][a-z0-9_-]{2,}", concept.get("title", "").lower()))
        points = set(re.findall(r"[a-z][a-z0-9_-]{2,}", " ".join(concept.get("key_points", [])).lower()))
        scores.append(3 * len(words & title) + len(words & points))
    return max(range(len(scores)), key=lambda index: scores[index]) if scores else 0


def show_review_concept(chapter: int, suggested: int, console) -> None:
    """Open one lesson concept without changing chapter progress."""
    try:
        concepts = load_chapter(chapter).get("concepts", [])
    except (ChapterNotFoundError, ChapterValidationError):
        console.print("[warning]That lesson is no longer available in this course version.[/warning]")
        return
    if not concepts:
        return
    console.print(f"[info]Chapter {chapter} concepts:[/info]")
    for index, concept in enumerate(concepts, 1):
        console.print(f"  {index}. {escape(str(concept.get('title', f'Concept {index}')))}")
    choice = input(f"Concept number (Enter for {suggested + 1}, q to cancel): ").strip().lower()
    if choice == "q":
        return
    index = suggested if not choice else (int(choice) - 1 if choice.isdigit() else -1)
    if not 0 <= index < len(concepts):
        console.print("[warning]Choose a listed concept number.[/warning]")
        return
    clear_screen()
    render_concept(concepts[index], index + 1, len(concepts), console)
    input("Press Enter to return to review...")


def offer_review_transfer(question: dict, console) -> None:
    """Offer an authored diagnosis and lab after a later recall."""
    transfer = question.get("review_transfer")
    if not transfer:
        return
    if input("Try a short workflow diagnosis? [y/N]: ").strip().lower() != "y":
        return

    console.print("[info]Broken workflow:[/info]")
    console.print(transfer["workflow"])
    console.print(Text(str(transfer['prompt']), style="info"))
    for index, choice in enumerate(transfer["choices"], 1):
        console.print(Text(f"  {index}. {choice}"))
    answer = input("Choice number (or q to stop): ").strip().lower()
    if answer == "q":
        return
    if answer != str(transfer["correct"]):
        console.print(Text(str(transfer['hint']), style="hint"))
        answer = input("Try once more (or q to stop): ").strip().lower()
        if answer == "q":
            return
    if answer == str(transfer["correct"]):
        console.print("[success]Diagnosis correct.[/success]")
    else:
        console.print("[warning]Review the dependency key before the lab.[/warning]")
    console.print(Text(str(transfer['explanation']), style="hint"))

    module = transfer["lab_module"]
    if input(f"Open Module {module} Boss Lab to apply this skill? [y/N]: ").strip().lower() == "y":
        from actionspath.cicd.labs import run_boss_lab
        run_boss_lab(module)
    else:
        console.print(f"[hint]When ready, run: actionspath lab {module}[/hint]")


def interactive_review() -> None:
    """Practice due questions without changing chapter navigation."""
    from actionspath.utils.progress import save_to_error_bank

    console = get_console()
    questions = get_error_bank_questions(count=10)
    if not questions:
        console.print("[info]No weak-area questions are due today.[/info]")
        input("Press Enter to continue...")
        return
    engine = QuizEngine(-1, {"questions": questions})
    engine.prepare_questions(error_bank_percent=0)
    for index, question in enumerate(engine.questions, 1):
        clear_screen()
        console.print(f"[info]Review {index}/{len(engine.questions)}[/info]")
        render_quiz_question(question, index, len(engine.questions), console)
        source = question.get("_source_chapter")
        if isinstance(source, int) and source >= 0:
            try:
                concepts = load_chapter(source).get("concepts", [])
            except (ChapterNotFoundError, ChapterValidationError):
                concepts = []
            suggested = suggest_review_concept(question.get("question", ""), concepts)
            title = concepts[suggested].get("title", "") if concepts else ""
            if concepts:
                console.print(f"[hint]Source: Chapter {source}. Type 'lesson' to open a concept (suggested: {escape(str(title))}).[/hint]")
        while True:
            answer = input("> ").strip()
            if answer.lower() in ("q", "quit"):
                return
            if answer.lower() == "lesson" and isinstance(source, int) and source >= 0:
                show_review_concept(source, suggested, console)
                continue
            if answer.lower() in ("s", "skip"):
                console.print(question.get('explanation', 'Review this topic and try again later.'), markup=False)
                input("Press Enter to continue...")
                break
            if engine._validate_answer(question, answer):
                retired = record_review_success(question.get("_question_key") or question.get("question", ""))
                console.print("[success]Correct. Weak item cleared.[/success]" if retired else "[success]Correct.[/success]")
                console.print(question.get('explanation', ''), markup=False)
                if retired:
                    offer_review_transfer(question, console)
                input("Press Enter to continue...")
                break
            save_to_error_bank(-1, question, answer)
            console.print("[warning]Not yet. This item will return in a later review.[/warning]")
            input("Press Enter to continue...")
            break


def interactive_reset():
    """Interactive reset progress flow."""
    console = get_console()

    clear_screen()
    print_banner()

    chapters = get_available_chapters()
    chapter_titles = get_chapter_titles()

    console.print()
    console.print("[chapter]Reset Progress[/chapter]")
    console.print()

    # Build options
    console.print("  [info]\\[a][/info] Reset ALL progress (start fresh)")
    for ch in chapters:
        title = chapter_titles.get(ch, f"Chapter {ch}")
        console.print(f"  [info]\\[{ch}][/info] Reset Chapter {ch}: {escape(str(title))}")
    console.print("  [info]\\[q][/info] Cancel")
    console.print()

    user_input = get_user_input()

    if user_input == "q":
        return

    if user_input == "a":
        # Confirm reset all
        console.print()
        console.print("[warning]This will reset ALL course progress.[/warning]")
        console.print("[hint]Type 'yes' to confirm, or press Enter to cancel:[/hint]")
        confirm = input("> ").strip().lower()
        if confirm == "yes":
            clear_progress(None)
            console.print()
            console.print("[success]All course progress has been reset.[/success]")
            console.print()
            console.print("[hint]Press Enter to continue...[/hint]")
            input()
        else:
            console.print("[info]Reset cancelled.[/info]")
            console.print()
            console.print("[hint]Press Enter to continue...[/hint]")
            input()
        return

    # Try to parse as chapter number
    try:
        chapter_num = int(user_input)
        if chapter_num in chapters:
            title = chapter_titles.get(chapter_num, f"Chapter {chapter_num}")
            console.print()
            console.print(f"[warning]This will reset progress for Chapter {chapter_num}: {escape(str(title))}[/warning]")
            console.print("[hint]Type 'yes' to confirm, or press Enter to cancel:[/hint]")
            confirm = input("> ").strip().lower()
            if confirm == "yes":
                clear_progress(chapter_num)
                console.print()
                console.print(f"[success]Progress reset for Chapter {chapter_num}.[/success]")
                console.print()
                console.print("[hint]Press Enter to continue...[/hint]")
                input()
            else:
                console.print("[info]Reset cancelled.[/info]")
                console.print()
                console.print("[hint]Press Enter to continue...[/hint]")
                input()
    except ValueError:
        pass  # Invalid input, just return to menu


def interactive_configure_ai():
    """Interactive AI configuration flow."""
    console = get_console()

    clear_screen()
    print_banner()

    console.print()
    console.print("[chapter]Configure AI Assistant[/chapter]")
    console.print()

    # Show current status
    if is_gemini_configured():
        console.print("[success]Status: AI is configured ✓[/success]")
        console.print()
        console.print("  [info]\\[c][/info] Change API key")
        console.print("  [info]\\[r][/info] Remove API key")
        console.print("  [info]\\[q][/info] Back to menu")
    else:
        console.print("[warning]Status: AI is not configured[/warning]")
        console.print()
        console.print("  [info]\\[s][/info] Set up API key")
        console.print("  [info]\\[q][/info] Back to menu")

    console.print()
    user_input = get_user_input()

    if user_input == "q":
        return

    if is_gemini_configured():
        if user_input == "c":
            # Change API key
            console.print()
            prompt_gemini_setup()
        elif user_input == "r":
            # Remove API key
            console.print()
            console.print("[warning]This will remove your saved API key.[/warning]")
            console.print("[hint]Type 'yes' to confirm, or press Enter to cancel:[/hint]")
            confirm = input("> ").strip().lower()
            if confirm == "yes":
                clear_gemini_api_key()
                console.print()
                console.print("[success]API key removed.[/success]")
                console.print()
                console.print("[hint]Press Enter to continue...[/hint]")
                input()
            else:
                console.print("[info]Cancelled.[/info]")
                console.print()
                console.print("[hint]Press Enter to continue...[/hint]")
                input()
    else:
        if user_input == "s":
            # Set up API key
            console.print()
            prompt_gemini_setup()


def interactive_configure_hands_on():
    """Interactive hands-on mode configuration flow."""
    console = get_console()

    clear_screen()
    print_banner()

    console.print()
    console.print("[chapter]Configure Hands-On Mode[/chapter]")
    console.print()

    current_mode = get_hands_on_mode()
    render_hands_on_toggle_menu(current_mode, console)

    console.print()
    user_input = get_user_input()

    if user_input == "t":
        # Toggle hands-on mode
        new_mode = not current_mode
        set_hands_on_mode(new_mode)

        console.print()
        if new_mode:
            console.print("[success]Hands-On Mode ENABLED![/success]")
            console.print("[dim]You'll now be able to practice Git and GitHub Actions commands.[/dim]")
            console.print("[dim]Make sure you have Git and GitHub CLI set up.[/dim]")
        else:
            console.print("[warning]Hands-On Mode DISABLED[/warning]")
            console.print("[dim]You'll learn theory and take quizzes only.[/dim]")
            console.print("[dim]Practice and Scenario sections will be skipped.[/dim]")

        console.print()
        console.print("[hint]Press Enter to continue...[/hint]")
        input()
    # 'b' or any other key returns to menu


def prompt_hands_on_mode_choice():
    """First-run prompt for hands-on mode selection.

    Shows welcome screen asking user to choose between Full Experience
    (uses local practice workspaces) or Theory Only mode.
    """
    console = get_console()

    clear_screen()
    print_banner()

    render_hands_on_choice(console)

    console.print()
    console.print("[hint]Enter your choice [1/2]:[/hint]")

    while True:
        try:
            user_input = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            # Default to theory mode if interrupted
            set_hands_on_mode(False)
            return

        if user_input == "1":
            set_hands_on_mode(True)
            console.print()
            console.print("[success]Full Experience mode enabled![/success]")
            console.print("[dim]Make sure you have Git and GitHub CLI set up.[/dim]")
            console.print("[dim]You can check your setup from the main menu \\[e].[/dim]")
            break
        elif user_input == "2":
            set_hands_on_mode(False)
            console.print()
            console.print("[info]Theory Only mode enabled.[/info]")
            console.print("[dim]You can enable hands-on mode later from the main menu \\[h].[/dim]")
            break
        else:
            console.print("[warning]Please enter 1 or 2[/warning]")

    console.print()
    console.print("[hint]Press Enter to continue...[/hint]")
    input()


def browse_chapters():
    """Browse and select chapters grouped by CKAD modules."""
    console = get_console()

    while True:
        clear_screen()
        print_banner()

        chapters = get_available_chapters()
        modules = load_modules()
        chapter_titles = get_chapter_titles()
        records = load_progress().get("chapters", {})

        if not chapters:
            console.print("[warning]No chapters found.[/warning]")
            input("\nPress Enter...")
            return

        console.print("[info]Browse Chapters by Module[/info]\n")

        # Display optional Chapter 0: Start Here
        if 0 in chapters:
            section_0 = get_chapter_section(0)
            status_0 = "[success]✓[/success]" if section_0 == "completed" else "[hint]→[/hint]" if section_0 in ("practice", "scenarios") else " "
            title_0 = chapter_titles.get(0, "Before Your First Workflow")
            console.print("[bold cyan]Getting Started (Prerequisites)[/bold cyan]")
            console.print(f"    {status_0} [info]\\[0][/info] {title_0} [bold green](Start Here - Optional)[/bold green]\n")

        # Group chapters by module
        for module in modules:
            module_name = module.get("name", "Unknown")
            module_chapters = module.get("chapters", [])

            # Calculate module completion
            completed_count = 0
            for ch_num in module_chapters:
                if ch_num in chapters:
                    section = get_chapter_section(ch_num)
                    if section == "completed":
                        completed_count += 1

            available_in_module = [c for c in module_chapters if c in chapters]
            if not available_in_module:
                continue

            total_in_module = len(available_in_module)

            # Module header
            console.print(f"[chapter]{module_name}[/chapter]")

            if total_in_module > 0:
                console.print(f"  [hint]{completed_count}/{total_in_module} completed[/hint]")

            # List chapters in this module
            for ch_num in module_chapters:
                if ch_num not in chapters:
                    continue

                title = chapter_titles.get(ch_num, f"Chapter {ch_num}")
                chapter_meta_item = load_chapter(ch_num)["chapter"]
                tags = []
                if chapter_meta_item.get("priority"):
                    tags.append(priority_label(chapter_meta_item.get("priority")))
                if chapter_meta_item.get("difficulty"):
                    tags.append(str(chapter_meta_item.get("difficulty")).capitalize())
                tag_text = f" [hint]({', '.join(tags)})[/hint]" if tags else ""
                section = get_chapter_section(ch_num)

                # Progress indicator
                if section == "completed":
                    status = "[success]✓[/success]"
                elif section in ("practice", "scenarios"):
                    status = "[hint]→[/hint]"
                elif get_current_concept(ch_num) > 0:
                    status = "[hint]○[/hint]"
                else:
                    status = " "

                metrics = records.get(str(ch_num), {}).get("scenario_metrics", {})
                skipped_count = sum(bool(item.get("skipped") and not item.get("passed"))
                                    for item in metrics.values() if isinstance(item, dict))
                retry_label = f" [warning]({skipped_count} skipped · r {ch_num})[/warning]" if skipped_count else ""
                console.print(f"    {status} [info]\\[{ch_num}][/info] {title}{tag_text}{retry_label}")

            # Boss Lab and optional recall indicators for this module
            mod_idx = module.get("id") or (modules.index(module) + 1)
            try:
                from actionspath.utils.progress import is_lab_completed
                lab_done = is_lab_completed(mod_idx)
                lab_icon = "[bold green]✓[/bold green]" if lab_done else "[bold yellow][/bold yellow]"
                console.print(f"    {lab_icon} [bold magenta]\\[lab {mod_idx}][/bold magenta] [bold yellow]Boss Lab {mod_idx}[/bold yellow]")
            except Exception:
                pass

            from actionspath.utils.progress import get_due_recall_modules, get_recall_state
            recall_state = get_recall_state(mod_idx)
            recall_mark = "[success]✓[/success]" if recall_state.get("passed") else "[hint]○[/hint]"
            due_label = " [warning](due)[/warning]" if mod_idx in get_due_recall_modules() else ""
            console.print(f"    {recall_mark} [info]\\[recall {mod_idx}][/info] Build from memory{due_label}")

            console.print()

        console.print("[hint]chapter number: open · 'r N': retry skipped · 'card N': recap · 'k N': practice recall · 'recall M' / 'lab M' · q: quit[/hint]")

        try:
            user_input = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return

        if user_input == "q":
            return
        if user_input == "":
            continue

        if user_input.startswith(("card ", "k ")):
            command, chapter_text = user_input.split(" ", 1)
            if chapter_text.isdigit() and int(chapter_text) in chapters:
                from actionspath.content.chapter_recall import run_recall
                run_recall(int(chapter_text), card=command == "card")
            else:
                console.print("[warning]Choose a listed chapter number.[/warning]")
            input("Press Enter to return to chapters...")
            continue

        if user_input.startswith("r "):
            chapter_text = user_input[2:].strip()
            if chapter_text.isdigit() and int(chapter_text) in chapters:
                retry_skipped_scenarios(int(chapter_text))
                continue
            console.print("[warning]Choose a listed chapter number.[/warning]")
            input("Press Enter...")
            continue

        if user_input.startswith("recall "):
            module_text = user_input[7:].strip()
            if module_text.isdigit() and 1 <= int(module_text) <= 6:
                from actionspath.cicd.recall import run_recall
                run_recall(int(module_text))
                continue
            console.print("[warning]Choose a module from 1 to 6.[/warning]")
            input("Press Enter...")
            continue

        if user_input.startswith("lab") or user_input.startswith("l"):
            parts = user_input.replace("lab", "").replace("l", "").strip()
            try:
                lab_mod = int(parts)
                if 1 <= lab_mod <= 6:
                    from actionspath.cicd.labs import run_boss_lab
                    run_boss_lab(lab_mod)
                    continue
            except ValueError:
                pass

        try:
            selected = int(user_input)
            if selected in chapters:
                title = chapter_titles.get(selected, f"Chapter {selected}")
                if get_chapter_section(selected) == "completed":
                    console.print()
                    console.print(f"[info]Chapter {selected} completed: {escape(str(title))}[/info]")
                    console.print("[hint]\\[c] Recall card  \\[k] Practice recall  \\[r] Retry skipped scenarios  \\[v] Revisit a section  \\[b] Back[/hint]")
                    try:
                        action = input("> ").strip().lower()[:1]
                    except (EOFError, KeyboardInterrupt):
                        return
                    if action == "c":
                        from actionspath.content.chapter_recall import run_recall
                        run_recall(selected, card=True)
                        input("Press Enter to return to chapters...")
                    elif action == "k":
                        from actionspath.content.chapter_recall import run_recall
                        run_recall(selected)
                        input("Press Enter to return to chapters...")
                    elif action == "r":
                        retry_skipped_scenarios(selected)
                    elif action == "v":
                        console.print("[hint]Section: \\[c]oncepts \\[p]ractice \\[s]cenarios \\[q]uiz[/hint]")
                        try:
                            choice = input("> ").strip().lower()[:1]
                        except (EOFError, KeyboardInterrupt):
                            return
                        section_map = {"c": "concepts", "p": "practice", "s": "scenarios", "q": "quiz"}
                        if choice in section_map:
                            run_chapter(selected, section_map[choice])
                            return
                    continue
                run_chapter(selected)
                return
            console.print(f"[warning]Chapter {selected} not found.[/warning]")
            input("Press Enter...")
        except ValueError:
            console.print("[warning]Enter a valid chapter number.[/warning]")
            input("Press Enter...")


def run_doctor():
    """Run CI/CD and GitHub Actions environment check."""
    console = get_console()
    clear_screen()
    print_banner()

    report = cicd_run_doctor()
    render_doctor_report(report, console=console)
    input("\nPress Enter to continue...")


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """Interactive CLI for learning CI/CD and GitHub Actions.

    Run without arguments to see the main menu.
    """
    if ctx.invoked_subcommand not in ("reset", "doctor", "config"):
        try:
            load_progress()
        except UnsupportedProgressVersion as error:
            typer.echo(f"Cannot read learner progress: {error}. Upgrade ActionsPath or back up the file before resetting.", err=True)
            raise typer.Exit(2) from error
    if ctx.invoked_subcommand is not None:
        return  # Subcommand specified, let it run

    # Auto-update check (silent, non-blocking)
    if should_check_for_updates():
        _perform_silent_update()

    # First-run: prompt for hands-on mode choice
    if not is_hands_on_configured():
        prompt_hands_on_mode_choice()

    # Opening the menu is not a learning action. Offer a catch-up before resuming.
    from actionspath.content.chapter_recall import offer_comeback
    offer_comeback()

    # Check for active session
    session = get_active_session()
    if session:
        if prompt_continue_session(session):
            run_chapter(session["chapter"], session["section"])
            # After returning, show menu
            while True:
                action, chapter = show_main_menu()
                if action == "quit":
                    return
                elif action in ("start", "continue"):
                    run_chapter(chapter)
                elif action == "browse":
                    browse_chapters()
                elif action == "review":
                    interactive_review()
                elif action == "chapter_recall":
                    from actionspath.content.chapter_recall import run_recall
                    run_recall()
                    get_console().print("[dim]Press Enter to return to the menu.[/dim]")
                    get_user_input()
                elif action == "configure_hands_on":
                    interactive_configure_hands_on()
                elif action == "doctor":
                    run_doctor()
                elif action == "configure_ai":
                    interactive_configure_ai()
                elif action == "reset":
                    interactive_reset()
            return

    # No active session - show main menu
    while True:
        action, chapter = show_main_menu()
        if action == "quit":
            return
        elif action in ("start", "continue"):
            run_chapter(chapter)
        elif action == "browse":
            browse_chapters()
        elif action == "review":
            interactive_review()
        elif action == "chapter_recall":
            from actionspath.content.chapter_recall import run_recall
            run_recall()
            get_console().print("[dim]Press Enter to return to the menu.[/dim]")
            get_user_input()
        elif action == "configure_hands_on":
            interactive_configure_hands_on()
        elif action == "doctor":
            run_doctor()
        elif action == "configure_ai":
            interactive_configure_ai()
        elif action == "reset":
            interactive_reset()


# Keep existing commands for power users
@app.command()
def start(
    chapter: int = typer.Argument(..., help="Chapter number to start"),
    reset: bool = typer.Option(False, "--reset", "-r", help="Reset progress"),
):
    """Start learning a specific chapter (power user command)."""
    clear_screen()
    if reset:
        clear_progress(chapter)
        run_chapter(chapter, "concepts")  # Explicit fresh start
    else:
        # Resume from saved progress if available
        run_chapter(chapter)  # Let run_chapter determine section from active session


@app.command()
def practice(
    chapter: int = typer.Argument(..., help="Chapter number for practice"),
):
    """Jump directly to command practice (power user command)."""
    run_chapter(chapter, "practice")


@app.command(name="list")
def list_chapters():
    """Browse available chapters (alias for browse)."""
    browse_chapters()


@app.command()
def reset(
    chapter: int = typer.Argument(None, help="Chapter number to reset (omit for all)"),
    all_chapters: bool = typer.Option(False, "--all", "-a", help="Reset all chapters"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
):
    """Reset progress for a chapter or the entire course."""
    console = get_console()

    # Determine what to reset
    if all_chapters or chapter is None:
        # Reset everything
        if not yes:
            console.print("[warning]This will reset ALL course progress.[/warning]")
            confirm = input("Are you sure? (y/N): ").strip().lower()
            if confirm != "y":
                console.print("[info]Reset cancelled.[/info]")
                return

        clear_progress(None)
        console.print("[success]All course progress has been reset.[/success]")
    else:
        # Reset specific chapter
        if not yes:
            console.print(f"[warning]This will reset progress for chapter {chapter}.[/warning]")
            confirm = input("Are you sure? (y/N): ").strip().lower()
            if confirm != "y":
                console.print("[info]Reset cancelled.[/info]")
                return

        clear_progress(chapter)
        console.print(f"[success]Progress reset for chapter {chapter}.[/success]")


@app.command()
def doctor():
    """Check environment and diagnose CI/CD and GitHub Actions tooling."""
    report = cicd_run_doctor()
    render_doctor_report(report, console=get_console())


@app.command()
def config(
    set_key: bool = typer.Option(False, "--set-key", help="Set Gemini API key"),
    clear_key: bool = typer.Option(False, "--clear-key", help="Clear Gemini API key"),
):
    """Manage ActionsPath configuration (Gemini API key)."""
    console = get_console()
    clear_screen()
    print_banner()

    if set_key:
        prompt_gemini_setup()
        return

    if clear_key:
        clear_gemini_api_key()
        console.print("[success]Gemini API key cleared.[/success]")
        return

    # Show current config status
    console.print("[info]Configuration Status[/info]\n")

    status = get_config_status()

    console.print(f"  [hint]Config file:[/hint] {escape(str(status['config_file']))}")
    console.print(f"  [hint]Config exists:[/hint] {'Yes' if status['config_exists'] else 'No'}")
    console.print()

    if status["gemini_configured"]:
        source = status["gemini_key_source"]
        if source == "config_file":
            source_display = "config file"
        else:
            source_display = f"environment variable ({source})"
        console.print(f"  [success]Gemini API:[/success] Configured (from {source_display})")
        console.print(f"  [hint]Model:[/hint] {status['gemini_model']}")
    else:
        console.print("  [warning]Gemini API:[/warning] Not configured")
        console.print()
        console.print("[hint]To enable AI debugging hints, run:[/hint]")
        console.print("  [success]actionspath config --set-key[/success]")

    console.print()
    input("Press Enter to continue...")


@app.command()
def scenarios(
    chapter: int = typer.Argument(..., help="Chapter number for scenarios"),
):
    """Jump directly to debugging scenarios (power user command)."""
    run_chapter(chapter, "scenarios")


@app.command()
def lab(
    module: int = typer.Argument(..., help="Module number for Boss Lab (1-6)"),
):
    """Launch an end-of-module capstone Boss Lab."""
    from actionspath.cicd.labs import run_boss_lab
    if module < 1 or module > 6:
        get_console().print("[bold red]Module number must be between 1 and 6.[/bold red]")
        return
    run_boss_lab(module)


@app.command()
def chapter_recall(
    chapter: int | None = typer.Argument(None, help="Chapter number; omit for due questions"),
    card: bool = typer.Option(False, "--card", help="Read the chapter reference without changing progress"),
    exam: bool = typer.Option(False, "--exam", help="Take an optional cumulative check"),
):
    """Revisit chapter ideas and answer scheduled questions."""
    from actionspath.content.chapter_recall import run_recall
    run_recall(chapter, card=card, exam=exam)


@app.command()
def recall(
    module: str = typer.Argument("due", help="Module number (1-6), or 'due' for scheduled recall"),
):
    """Build a workflow from memory without changing chapter progress."""
    from actionspath.cicd.recall import run_recall
    from actionspath.utils.progress import get_due_recall_modules
    if module == "due":
        due = get_due_recall_modules()
        if not due:
            get_console().print("[info]No build-from-memory exercises are due. Choose a module with 'actionspath recall 1'.[/info]")
            return
        for number in due:
            if not run_recall(number):
                break
        return
    if not module.isdigit() or int(module) not in range(1, 7):
        get_console().print("[warning]Choose a module from 1 to 6, or 'due'.[/warning]")
        return
    run_recall(int(module))


@app.command(name="next")
def next_step():
    """Recommend the highest-value next action."""
    console = get_console()
    from actionspath.content.chapter_recall import due_items
    due_recall = due_items()
    due_review = get_due_review_count()
    progress = load_progress()
    records = progress.get("chapters", {})
    chapters = get_available_chapters()
    active = get_active_session()
    next_chapter = next((ch for ch in chapters if records.get(str(ch), {}).get("section") != "completed"), None)
    if due_recall:
        console.print(f"[info]Recommended: review {len(due_recall)} due chapter recall question(s).[/info]")
        console.print("[hint]Run: actionspath chapter-recall[/hint]")
    elif due_review:
        console.print(f"[info]Recommended: clear {due_review} weak review question(s).[/info]")
        console.print("[hint]Run: actionspath review[/hint]")
    elif active:
        console.print(f"[info]Recommended: continue Chapter {active['chapter']} at {active['section']}.[/info]")
        console.print(f"[hint]Run: actionspath start {active['chapter']}[/hint]")
    elif next_chapter is not None:
        title = ""
        try:
            title = load_chapter(next_chapter)["chapter"]["title"]
        except (ChapterNotFoundError, ChapterValidationError):
            pass
        console.print(f"[info]Recommended: start Chapter {next_chapter}: {title}.[/info]")
        console.print(f"[hint]Run: actionspath start {next_chapter}[/hint]")
    else:
        console.print("[success]All chapters are complete. Try recall or a boss lab to keep skills sharp.[/success]")


@app.command()
def explain(chapter: int = typer.Argument(..., help="Chapter number to explain from memory")):
    """Explain a chapter's key ideas from memory and self-rate the result."""
    from actionspath.content.chapter_recall import _run_explain
    _run_explain(chapter)


@app.command()
def search(term: str = typer.Argument(..., help="Text to search across chapter content")):
    """Search chapter titles, summaries, concepts, and questions without changing progress."""
    console = get_console()
    needle = term.lower()
    hits = []
    for number in get_available_chapters():
        try:
            chapter = load_chapter(number)
        except (ChapterNotFoundError, ChapterValidationError):
            continue
        title = chapter["chapter"].get("title", "")
        haystacks = [title, chapter["chapter"].get("description", "")]
        haystacks += chapter.get("chapter_summary", [])
        haystacks += [c.get("title", "") + " " + c.get("content", "") for c in chapter.get("concepts", [])]
        haystacks += [s.get("title", "") for s in chapter.get("scenarios", [])]
        haystacks += [q.get("question", "") + " " + q.get("explanation", "") for q in chapter.get("quiz", {}).get("questions", [])]
        for text in haystacks:
            if needle in str(text).lower():
                hits.append((number, title, " ".join(str(text).split())[:140]))
                break
    if not hits:
        console.print(f"[warning]No matches for {term!r}.[/warning]")
        return
    console.print(f"[info]{len(hits)} chapter(s) matched {term!r}:[/info]")
    for number, title, snippet in hits:
        console.print(f"  [info]\\[{number}][/info] {escape(str(title))} — {escape(snippet)}")


@app.command()
def stats():
    """Display course progress, score, level, streaks, and Boss Lab completions."""
    console = get_console()
    chapters = get_available_chapters()
    course_chapters = [c for c in chapters if c > 0]
    total_chapters = len(course_chapters)
    if total_chapters > 0:
        course_progress = get_course_progress(total_chapters)
        all_content = get_all_chapter_content_counts()
        time_remaining = estimate_course_time_remaining(all_content)
        render_course_progress(
            course_progress["completed_chapters"],
            course_progress["total_chapters"],
            time_remaining,
            console,
        )
        console.print()

    gamification = get_gamification_status()
    render_player_status(
        total_score=gamification["total_score"],
        level=gamification["current_level"],
        level_name=gamification["level_name"],
        progress_to_next=gamification["progress_to_next"],
        streak_current=gamification["streak"].get("current", 0),
        streak_longest=gamification["streak"].get("longest", 0),
        console=console,
    )
    from actionspath.utils.progress import get_completed_labs
    mastered = sum(get_chapter_learning_status(ch)["mastered"] for ch in course_chapters)
    finished = sum(get_chapter_learning_status(ch)["finished"] for ch in course_chapters)
    labs = get_completed_labs()
    console.print(f"[info]Chapters finished: {finished}/{total_chapters}  Mastered: {mastered}/{total_chapters}[/info]")
    console.print(f"[info]Boss labs passed: {', '.join(map(str, labs)) if labs else 'none'}[/info]")
    console.print(f"[info]Weak-area questions due: {get_due_review_count()}[/info]")
    from actionspath.content.chapter_recall import due_items
    console.print(f"[info]Chapter recall questions due: {len(due_items())}[/info]")
    from actionspath.utils.progress import get_due_recall_modules
    console.print(f"[info]Build-from-memory exercises due: {len(get_due_recall_modules())}[/info]")
    console.print(f"[info]Weak-area questions recalled later: {get_later_recall_count()}[/info]")
    first_try = get_first_try_summary()
    if first_try["total"]:
        console.print(f"[info]First-try accuracy: {first_try['correct']}/{first_try['total']} ({first_try['percentage']}%)[/info]")


@app.command()
def review():
    """Practice due weak-area questions without advancing the course."""
    interactive_review()


if __name__ == "__main__":
    app()
