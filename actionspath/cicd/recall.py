"""Optional build-from-memory exercises, separate from chapter and lab progress."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml
from rich.markup import escape
from rich.panel import Panel

from actionspath.cicd.labs import BossLab, validate_boss_lab
from actionspath.console import clear_screen, get_console
from actionspath.utils.progress import get_due_recall_modules, get_recall_state, record_recall_attempt


@dataclass
class RecallExercise:
    module: int
    title: str
    task: str
    workflow: str
    explanation_prompt: str
    rubric: list[str]
    hints: list[str]
    objectives: list[dict]


def load_recall(module: int) -> RecallExercise | None:
    if module not in range(1, 7):
        return None
    path = Path(__file__).resolve().parent.parent / "data" / "recall" / f"recall-{module:02d}.yaml"
    if not path.is_file():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))["recall"]
    return RecallExercise(module, data["title"], data["task"], data["workflow"],
                          data["explanation_prompt"], data["rubric"], data["hints"],
                          data["objectives"])


def recall_workspace(exercise: RecallExercise) -> Path:
    root = Path.home() / ".actionspath" / "recall"
    workspace = root / f"module-{exercise.module:02d}"
    if workspace.is_symlink() or workspace.resolve().parent != root.resolve():
        raise ValueError("Recall workspace must be inside the recall directory")
    workspace.mkdir(parents=True, exist_ok=True)
    relative = Path(exercise.workflow)
    target = (workspace / relative).resolve()
    if relative.is_absolute() or not target.is_relative_to(workspace.resolve()):
        raise ValueError("Recall workflow path escapes its workspace")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.touch(exist_ok=True)
    explanation = workspace / "explanation.md"
    if explanation.is_symlink():
        raise ValueError("Recall explanation must be a regular file in its workspace")
    explanation.touch(exist_ok=True)
    return workspace


def _edit(path: Path) -> None:
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR")
    if editor:
        args = shlex.split(editor)
    else:
        args = [next((name for name in ("nano", "vim", "vi", "code") if shutil.which(name)), "vi")]
    if not args:
        raise ValueError("Editor command is empty")
    subprocess.run([*args, str(path)], check=False)


def run_recall(module: int) -> bool:
    """Open one exercise. Never change the active chapter or award chapter points."""
    console = get_console()
    exercise = load_recall(module)
    if exercise is None:
        console.print(f"[warning]No recall exercise for module {module}.[/warning]")
        return False
    workspace = recall_workspace(exercise)
    workflow = workspace / exercise.workflow
    explanation = workspace / "explanation.md"
    state = get_recall_state(module)
    archived = False
    if state.get("last_passed") and module in get_due_recall_modules() and (
        workflow.read_text(encoding="utf-8").strip() or explanation.read_text(encoding="utf-8").strip()
    ):
        history = workspace / "history" / f"attempt-{state.get('attempts', 0)}"
        if history.is_symlink() or history.resolve().parent != (workspace / "history").resolve():
            raise ValueError("Recall history must stay inside its workspace")
        history.mkdir(parents=True, exist_ok=True)
        shutil.copy2(workflow, history / "workflow.yml")
        shutil.copy2(explanation, history / "explanation.md")
        workflow.write_text("", encoding="utf-8")
        explanation.write_text("", encoding="utf-8")
        archived = True
    lab = BossLab(module=module, id=f"recall-{module:02d}", title=exercise.title,
                  badge="", scenario_type="recall", briefing=exercise.task,
                  objectives=exercise.objectives)
    hints_seen = 0
    while True:
        clear_screen()
        console.print(Panel(escape(exercise.task), title=f"Build from memory · Module {module}: {escape(exercise.title)}"))
        console.print(f"[dim]Workflow: {escape(str(workflow))}[/dim]")
        console.print(f"[dim]Explanation: {escape(str(explanation))}[/dim]")
        if archived:
            console.print("[hint]Scheduled recall starts blank. Your earlier files were saved in workspace history.[/hint]")
            archived = False
        state = get_recall_state(module)
        if state.get("passed"):
            console.print("[success]Previously completed. You can practice again without changing chapter progress.[/success]")
        if state.get("missed"):
            console.print("[warning]Revisit from last attempt:[/warning]")
            titles = {item["id"]: item["title"] for item in exercise.objectives}
            titles.update({f"rubric-{index}": item for index, item in enumerate(exercise.rubric, 1)})
            for item in state["missed"]:
                console.print(f"  • {escape(titles.get(item, item))}")
        console.print("[hint]Write the workflow from an empty file. Then explain your design in explanation.md.[/hint]")
        console.print("[info]\\[w] Edit workflow  \\[e] Edit explanation  \\[v] Check  \\[h] Hint  \\[r] Start fresh  \\[q] Return[/info]")
        try:
            choice = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return False
        if choice == "q":
            return False
        if choice in ("w", "e"):
            try:
                _edit(workflow if choice == "w" else explanation)
            except (OSError, ValueError) as exc:
                console.print(f"[warning]Could not open editor: {escape(str(exc))}[/warning]")
                input("Press Enter to continue...")
        elif choice == "h":
            if hints_seen < len(exercise.hints):
                console.print(f"[hint]{escape(exercise.hints[hints_seen])}[/hint]")
                hints_seen += 1
            else:
                console.print("[hint]All hints shown. Try the check for specific feedback.[/hint]")
            input("Press Enter to continue...")
        elif choice == "r":
            if input("Clear both recall files and start again? (y/N): ").strip().lower() == "y":
                workflow.write_text("", encoding="utf-8")
                explanation.write_text("", encoding="utf-8")
        elif choice == "v":
            result = validate_boss_lab(workspace, lab)
            for objective in result.objectives:
                status = "[success]PASS[/success]" if objective.passed else "[warning]REVISIT[/warning]"
                console.print(f"{status} {escape(objective.title)}")
                if not objective.passed:
                    console.print(f"  [dim]{escape(objective.message)}[/dim]")
            prose = explanation.read_text(encoding="utf-8").strip()
            console.print(f"\n[info]Explain: {escape(exercise.explanation_prompt)}[/info]")
            if prose:
                console.print(Panel(escape(prose), title="Your explanation"))
                console.print("[hint]Self-check: Does your explanation cover these ideas?[/hint]")
                for item in exercise.rubric:
                    console.print(f"  • {escape(item)}")
            else:
                console.print("[warning]Write a short explanation before marking this complete.[/warning]")
            weak_ideas = []
            if result.success and prose:
                for index, item in enumerate(exercise.rubric, 1):
                    if input(f"Explained idea {index} from memory? (y/N): ").strip().lower() != "y":
                        weak_ideas.append(f"rubric-{index}")
            understood = bool(prose) and not weak_ideas
            record_recall_attempt(module, passed=result.success and understood,
                                  missed=[item.id for item in result.objectives if not item.passed]
                                  + weak_ideas + ([] if prose else ["explanation"]),
                                  hints_used=hints_seen)
            if result.success and understood:
                console.print("[success]Recall complete. Your next recall is scheduled later.[/success]")
                input("Press Enter to return...")
                return True
            console.print("[hint]Your files are saved. Revisit any missed points, then check again later.[/hint]")
            input("Press Enter to continue...")
