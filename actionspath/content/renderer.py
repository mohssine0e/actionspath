"""Content renderer for ActionsPath using Rich."""

import re
from typing import Any

from rich.columns import Columns
from rich.console import Console, Group
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress_bar import ProgressBar
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

from actionspath.console import get_console


_BOX_CHARS = "┌┐└┘├┤┬┴┼│─╔╗╚╝╠╣║═╭╮╰╯"
_FENCED_BLOCK = re.compile(r"(^[ \t]*```[^\n]*\n.*?^[ \t]*```[ \t]*$)", re.MULTILINE | re.DOTALL)


def _align_box_edges(body: str) -> str:
    """Correct small spacing errors on nested box edges."""
    aligned = []
    active = []
    for line in body.splitlines():
        active.extend((m.start(), m.end() - 1) for m in re.finditer(r"┌─+┐", line))
        for left, right in sorted(active, reverse=True):
            if left >= len(line) or line[left] != "│":
                continue
            candidates = [pos for pos in range(max(left + 1, right - 3), min(len(line), right + 4))
                          if line[pos] == "│"]
            if candidates:
                pos = min(candidates, key=lambda value: abs(value - right))
                if pos > right and line[right:pos].strip():
                    continue
                if pos < right and line[pos + 1:right + 1].strip():
                    continue
                line = line[:pos] + " " * max(0, right - pos) + line[pos:] if pos < right else line[:right] + line[pos:]
        active = [(left, right) for left, right in active
                  if not (left < len(line) and line[left] == "└" and
                          abs(line.find("┘", left) - right) <= 3)]
        aligned.append(line)
    return "\n".join(aligned)


def _diagram_outline(body: str) -> str:
    """Keep labels readable when a boxed diagram is wider than the terminal."""
    lines = []
    for line in body.splitlines():
        cells = []
        for cell in re.split(r"[│║┃]", line):
            readable = cell.strip(" " + _BOX_CHARS)
            readable = re.sub(r"[─═-]*[►▶>][─═-]*", " → ", readable).strip()
            if readable and not all(char in _BOX_CHARS + " +-<>vV" for char in readable):
                cells.append(readable)
        if cells:
            lines.append(" → ".join(cells))
    return "\n".join(lines)


def _concept_content(content: str, console: Console, has_structured_diagram: bool = False) -> Any:
    """Avoid Markdown wrapping border glyphs in fenced diagrams."""
    parts = []
    cursor = 0
    found_diagram = False
    for match in _FENCED_BLOCK.finditer(content):
        block = match.group(0)
        if not any(char in block for char in _BOX_CHARS):
            continue
        found_diagram = True
        if match.start() > cursor:
            parts.append(Markdown(content[cursor:match.start()].strip()))
        if not has_structured_diagram:
            body = block.split("\n", 1)[1].rsplit("\n", 1)[0]
            if max(map(len, body.splitlines()), default=0) > (console.width or 80) - 8:
                body = _diagram_outline(body)
            else:
                body = _align_box_edges(body)
            parts.append(Text(body, style="cyan", overflow="fold"))
        cursor = match.end()
    if not found_diagram:
        return Markdown(content)
    if content[cursor:].strip():
        parts.append(Markdown(content[cursor:].strip()))
    return Group(*parts)


def render_concepts(concepts: list[dict[str, Any]], console: Console | None = None) -> None:
    """Render a list of concepts to the console.

    Args:
        concepts: List of concept dictionaries with 'title', 'content', and optional 'key_points'.
        console: Optional Rich console to use. If None, uses the global console.
    """
    if console is None:
        console = get_console()

    for i, concept in enumerate(concepts):
        render_concept(concept, i + 1, len(concepts), console)
        console.print()  # Add spacing between concepts


def render_concept(
    concept: dict[str, Any],
    index: int,
    total: int,
    console: Console | None = None,
) -> None:
    """Render a single concept to the console.

    Args:
        concept: Concept dictionary with 'title', 'content', and optional 'key_points'.
        index: The concept number (1-based).
        total: Total number of concepts.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    title = concept.get("title", "Untitled")
    content = concept.get("content", "")
    key_points = concept.get("key_points", [])

    # Create the panel title with progress indicator
    panel_title = f"[chapter]{index}/{total}[/chapter] {title}"

    # Render content as markdown
    md_content = _concept_content(content, console, bool(concept.get("diagram")))

    # Create panel with content
    panel = Panel(
        md_content,
        title=panel_title,
        title_align="left",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)

    # Render key points if present
    if key_points:
        render_key_points(key_points, console)

    # Render architecture diagram if present
    diagram = concept.get("diagram")
    if diagram:
        render_terminal_diagram(diagram, console)


def render_terminal_diagram(
    diagram: str | dict[str, Any],
    console: Console | None = None,
) -> None:
    """Dispatch to appropriate terminal diagram archetype or fallback to ascii."""
    if console is None:
        console = get_console()

    if not isinstance(diagram, dict):
        render_ascii_diagram(diagram, console)
        return

    d_type = diagram.get("type")
    if d_type == "tree":
        render_tree_diagram(diagram, console)
    elif d_type in ("pipeline_dag", "pipeline"):
        render_pipeline_dag(diagram, console)
    elif d_type == "sequence":
        render_sequence_timeline(diagram, console)
    elif d_type == "state_flow":
        render_state_flow(diagram, console)
    else:
        render_ascii_diagram(diagram, console)


def render_tree_diagram(data: dict[str, Any], console: Console) -> None:
    """Render a structural hierarchy using rich.tree.Tree."""
    title = data.get("title", "Execution Hierarchy")
    root_data = data.get("root", {})
    if not root_data:
        render_ascii_diagram(data, console)
        return

    root_label = root_data.get("label", "Root")
    root_badge = root_data.get("badge", "")
    badge_str = f" [dim]({root_badge})[/dim]" if root_badge else ""
    tree = Tree(f"[bold yellow]{root_label}[/bold yellow]{badge_str}")

    def add_children(parent_node, children_list):
        for item in children_list:
            lbl = item.get("label", "")
            badge = item.get("badge", "")
            badge_text = f" [dim cyan]({badge})[/dim cyan]" if badge else ""

            if "job" in lbl.lower():
                node_text = f"[bold magenta]{lbl}[/bold magenta]{badge_text}"
            elif "step" in lbl.lower() or "action" in lbl.lower():
                node_text = f"[green]{lbl}[/green]{badge_text}"
            elif "workflow" in lbl.lower():
                node_text = f"[bold cyan]{lbl}[/bold cyan]{badge_text}"
            else:
                node_text = f"[white]{lbl}[/white]{badge_text}"

            child_node = parent_node.add(node_text)
            if "children" in item and item["children"]:
                add_children(child_node, item["children"])

    if "children" in root_data:
        add_children(tree, root_data["children"])

    panel = Panel(
        tree,
        title=f"[bold green]{title}[/bold green]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)


def render_pipeline_dag(data: dict[str, Any], console: Console) -> None:
    """Render multi-job dependency graph (DAG) or parallel matrix stages with generous width."""
    title = data.get("title", "Pipeline Dependency Graph")
    stages = data.get("stages", [])
    if not stages:
        render_ascii_diagram(data, console)
        return

    width = console.width or 80
    min_col_width = 36
    num_stages = len(stages)
    needed_width = num_stages * min_col_width + (num_stages - 1) * 6 + 10
    use_horizontal = width >= needed_width and num_stages <= 3

    if use_horizontal:
        grid = Table.grid(padding=(0, 1))
        for idx in range(num_stages * 2 - 1):
            grid.add_column()

        row_items = []
        for idx, stage in enumerate(stages):
            if idx > 0:
                row_items.append(Text("\n ──▶ \n", style="bold cyan"))

            st_name = stage.get("name", f"Stage {idx+1}")
            jobs = stage.get("jobs", [])
            steps = stage.get("steps", [])
            needs = stage.get("needs", [])
            badge = stage.get("badge", "")

            lines = []
            if badge:
                lines.append(f"[dim]Environment:[/dim] [cyan]{badge}[/cyan]")
            if needs:
                lines.append(f"[dim]Dependencies:[/dim] needs [yellow]{', '.join(needs)}[/yellow]")

            for j in jobs:
                j_name = j.get("name", j) if isinstance(j, dict) else str(j)
                runner = f"  [dim cyan]({j.get('runner')})[/dim cyan]" if isinstance(j, dict) and "runner" in j else ""
                lines.append(f"[bold white]• {j_name}[/bold white]{runner}")

            for s in steps:
                s_lbl = s.get("label", s) if isinstance(s, dict) else str(s)
                lines.append(f"[white]• {s_lbl}[/white]")

            stage_panel = Panel(
                "\n".join(lines) if lines else "[dim]No tasks[/dim]",
                title=f"[bold cyan]{st_name}[/bold cyan]",
                title_align="left",
                border_style="blue",
                padding=(0, 2),
            )
            row_items.append(stage_panel)

        grid.add_row(*row_items)
        outer_panel = Panel(
            grid,
            title=f"[bold green]{title}[/bold green]",
            border_style="cyan",
            padding=(1, 2),
        )
        console.print(outer_panel)
    else:
        elements = []
        for idx, stage in enumerate(stages):
            st_name = stage.get("name", f"Stage {idx+1}")
            jobs = stage.get("jobs", [])
            steps = stage.get("steps", [])
            needs = stage.get("needs", [])
            badge = stage.get("badge", "")

            lines = []
            if badge:
                lines.append(f"[dim]Environment:[/dim] [cyan]{badge}[/cyan]")
            if needs:
                lines.append(f"[dim]Dependencies:[/dim] needs [yellow]{', '.join(needs)}[/yellow]")

            for j in jobs:
                j_name = j.get("name", j) if isinstance(j, dict) else str(j)
                runner = f"  [dim cyan]({j.get('runner')})[/dim cyan]" if isinstance(j, dict) and "runner" in j else ""
                lines.append(f"[bold white]• {j_name}[/bold white]{runner}")

            for s in steps:
                s_lbl = s.get("label", s) if isinstance(s, dict) else str(s)
                lines.append(f"[white]• {s_lbl}[/white]")

            elements.append(
                Panel(
                    "\n".join(lines) if lines else "[dim]No tasks[/dim]",
                    title=f"[bold cyan]{st_name}[/bold cyan]",
                    title_align="left",
                    border_style="blue",
                    padding=(0, 2),
                )
            )
            if idx < len(stages) - 1:
                elements.append(Text("         │\n         ▼", style="bold cyan"))

        group_content = Table.grid()
        for elem in elements:
            group_content.add_row(elem)

        outer_panel = Panel(
            group_content,
            title=f"[bold green]{title}[/bold green]",
            border_style="cyan",
            padding=(1, 2),
        )
        console.print(outer_panel)


def render_sequence_timeline(data: dict[str, Any], console: Console) -> None:
    """Render chronological protocol exchange (e.g. OIDC handshake)."""
    title = data.get("title", "Protocol Sequence")
    steps = data.get("steps", [])
    if not steps and "messages" in data:
        steps = []
        for idx, m in enumerate(data.get("messages", [])):
            steps.append({
                "step": idx + 1,
                "from": m.get("from", "Runner"),
                "to": m.get("to", "Service"),
                "action": m.get("label", ""),
                "desc": m.get("desc", ""),
            })

    if not steps:
        render_ascii_diagram(data, console)
        return

    table = Table(
        show_header=True,
        header_style="bold cyan",
        border_style="dim",
        padding=(0, 1),
        expand=True,
    )
    table.add_column("#", style="bold yellow", width=3, justify="center")
    table.add_column("From", style="magenta", width=14)
    table.add_column("", style="bold green", width=3, justify="center")
    table.add_column("To", style="cyan", width=14)
    table.add_column("Action / Description", style="white")

    for idx, s in enumerate(steps):
        s_num = str(s.get("step", idx + 1))
        origin = s.get("from", "Runner")
        target = s.get("to", "Service")
        action = s.get("action", "")
        desc = s.get("desc", "")
        full_action = f"[bold]{action}[/bold]\n[dim]{desc}[/dim]" if desc else action
        table.add_row(s_num, origin, "──▶", target, full_action)

    panel = Panel(
        table,
        title=f"[bold green]{title}[/bold green]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)


def render_state_flow(data: dict[str, Any], console: Console) -> None:
    """Render state transitions (e.g. Blue/Green traffic flips or Canary gates)."""
    title = data.get("title", "Deployment State Transition")
    before = data.get("before", {})
    after = data.get("after", {})

    def format_state_lines(state_items):
        lines = []
        for it in state_items:
            lbl = it.get("label", "")
            traffic = it.get("traffic", "")
            status = it.get("status", "")
            color = it.get("color", "white")
            lines.append(f"[{color}]• {lbl}[/{color}] [bold]{traffic}[/bold]\n  [dim]{status}[/dim]")
        return "\n\n".join(lines)

    p_before = Panel(
        format_state_lines(before.get("state", [])),
        title=f"[bold yellow]{before.get('title', 'Before')}[/bold yellow]",
        border_style="blue",
        padding=(1, 1),
    )
    p_after = Panel(
        format_state_lines(after.get("state", [])),
        title=f"[bold green]{after.get('title', 'After')}[/bold green]",
        border_style="green",
        padding=(1, 1),
    )

    width = console.width or 80
    if width >= 110:
        grid = Table.grid(padding=(0, 1))
        grid.add_column(ratio=1)
        grid.add_column(width=10, justify="center")
        grid.add_column(ratio=1)
        grid.add_row(p_before, Text("\n\n ──▶ \n(switch)", style="bold yellow"), p_after)
        content = grid
    else:
        grid = Table.grid(padding=(0, 1))
        grid.add_row(p_before)
        grid.add_row(Text("      ▼ (Traffic Switch)", style="bold yellow"))
        grid.add_row(p_after)
        content = grid

    panel = Panel(
        content,
        title=f"[bold green]{title}[/bold green]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)


def render_ascii_diagram(
    diagram: str | dict[str, str],
    console: Console | None = None,
) -> None:
    """Render an ASCII/Unicode architecture or pipeline diagram."""
    if console is None:
        console = get_console()

    if isinstance(diagram, dict):
        diag_title = diagram.get("title", "Architecture Diagram")
        diag_body = diagram.get("diagram", "")
    else:
        diag_title = "Architecture Diagram"
        diag_body = str(diagram)

    if not diag_body.strip():
        return

    if max(map(len, diag_body.splitlines()), default=0) > (console.width or 80) - 8:
        diag_body = _diagram_outline(diag_body)

    panel = Panel(
        Text(diag_body, style="bold cyan"),
        title=f"[bold green]{diag_title}[/bold green]",
        border_style="bright_blue",
        padding=(1, 2),
    )
    console.print(panel)


def render_key_points(key_points: list[str], console: Console | None = None) -> None:
    """Render key points as a bullet list.

    Args:
        key_points: List of key point strings.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print("[success]Key Points:[/success]")
    bullets = Table.grid(expand=True, padding=(0, 1))
    bullets.add_column(width=1, no_wrap=True)
    bullets.add_column(ratio=1, overflow="fold")
    for point in key_points:
        bullets.add_row(Text("•", style="success"), Text(point))
    console.print(bullets)


def render_compact_breadcrumb(
    chapter_num: int,
    chapter_title: str,
    section: str,
    current: int | None = None,
    total: int | None = None,
    console: Console | None = None,
) -> None:
    """Render a 1-line compact header that prevents terminal scrolling."""
    if console is None:
        console = get_console()

    part = f"({current}/{total})" if current is not None and total is not None else ""
    console_width = getattr(console, "width", 80)
    if not isinstance(console_width, int):
        console_width = 80
    if console_width < 70:
        line = Text.assemble(
            (f"Chapter {chapter_num}: {chapter_title}", "bold magenta"),
            ("\n", ""),
            (f"{section} {part}".strip(), "yellow"),
        )
    else:
        line = Text.assemble(
            ("ActionsPath", "bold cyan"),
            (" › ", "dim"),
            (f"Chapter {chapter_num}: {chapter_title}", "bold magenta"),
            (" › ", "dim"),
            (f"{section} {part}".strip(), "yellow"),
        )
    console.print(Panel(line, border_style="cyan", padding=(0, 1), width=console_width))


def render_chapter_header(
    chapter: dict[str, Any],
    console: Console | None = None,
) -> None:
    """Render the chapter header.

    Args:
        chapter: Chapter metadata dictionary with 'number', 'title', 'description'.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    number = chapter.get("number", "?")
    title = chapter.get("title", "Untitled")
    description = chapter.get("description", "")

    console.print()
    console.print(f"[chapter]Chapter {number}: {title}[/chapter]")
    if description:
        console.print(f"[hint]{description}[/hint]")
    objectives = chapter.get("objectives", [])
    if objectives:
        console.print("[info]You will be able to:[/info]")
        for objective in objectives:
            console.print(f"  • {objective}")
    console.print()


def render_progress_bar(
    index: int,
    total: int,
    console: Console | None = None,
) -> None:
    """Render a progress bar showing concept completion.

    Args:
        index: Current concept index (1-based).
        total: Total number of concepts.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    percentage = int((index / total) * 100)

    # Create progress bar with styling
    progress_bar = ProgressBar(
        total=total,
        completed=index,
        width=16,
        complete_style="cyan",
        finished_style="bold green",
    )

    # Use Table.grid for inline layout
    table = Table.grid(padding=(0, 1))
    table.add_column()  # Label
    table.add_column()  # Progress bar
    table.add_column()  # Status text

    table.add_row(
        Text("Progress:", style="cyan"),
        progress_bar,
        Text(f"{index}/{total} ({percentage}%)", style="dim italic"),
    )

    console.print()
    console.print(table)


def render_navigation_help(
    index: int,
    total: int,
    console: Console | None = None,
) -> None:
    """Render navigation help for interactive mode.

    Args:
        index: Current concept index (1-based).
        total: Total number of concepts.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()

    # Build navigation options
    # Use backslash to escape brackets: \[ becomes literal [
    nav_parts = []
    if index > 1:
        nav_parts.append("[info]\\[p][/info]rev")
    if index < total:
        nav_parts.append("[info]\\[n][/info]xt")
    else:
        # Last concept - show continue to practice
        nav_parts.append("[info]\\[c][/info]ontinue")
    nav_parts.append("[info]\\[?][/info] Ask AI")
    nav_parts.append("[info]\\[b][/info]ack to menu")
    nav_parts.append("[info]\\[q][/info]uit")

    nav_text = "  ".join(nav_parts)
    console.print(nav_text)


def _clean_practice_instructions(instructions: str) -> str:
    """Normalize practice instructions by removing rigid labels and trailing prompts."""
    if not instructions:
        return ""
    import re

    # Strip rigid labels like "**What we're doing:**"
    text = re.sub(r"\*\*What we(?:'re| are) doing:\*\*\s*", "", instructions, flags=re.IGNORECASE)
    # Preserve the explanation as a natural paragraph.
    text = re.sub(r"\*\*Why this matters:\*\*\s*", "", text, flags=re.IGNORECASE)
    # Strip trailing redundant "Run this command:" prompts
    text = re.sub(r"\n+Run this command:\s*$", "", text, flags=re.IGNORECASE)
    return text.strip()


def render_command_practice(
    practice: dict[str, Any],
    index: int,
    total: int,
    console: Console | None = None,
) -> None:
    """Render a single command practice item.

    Args:
        practice: Practice dictionary with 'title', 'instructions', 'command_hint'.
        index: The practice number (1-based).
        total: Total number of practices.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    title = practice.get("title", "Untitled Practice")
    raw_instructions = practice.get("instructions", "")
    instructions = _clean_practice_instructions(raw_instructions)
    points = practice.get("points", 0)

    # Create panel title with progress indicator
    panel_title = f"[chapter]{index}/{total}[/chapter] {title}"
    if points > 0:
        panel_title += f"  [points]+{points} pts[/points]"

    # Build content
    content_parts = []

    # Instructions as markdown
    if instructions:
        content_parts.append(Markdown(instructions.strip()))

    # Create panel
    panel = Panel(
        "\n".join(str(p) for p in content_parts) if len(content_parts) > 1 else content_parts[0] if content_parts else "",
        title=panel_title,
        title_align="left",
        border_style="green",
        padding=(1, 2),
    )
    console.print(panel)

    if practice.get("kind") == "decision":
        console.print(_labeled_options(practice["validation"]["options"]))


def render_practice_navigation_help(
    index: int,
    total: int,
    console: Console | None = None,
) -> None:
    """Render navigation help for practice mode.

    Args:
        index: Current practice index (1-based).
        total: Total number of practices.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    console.print("[hint]Run the command above, then:[/hint]")

    # Build navigation options
    nav_parts = []
    if index > 1:
        nav_parts.append("[info]\\[p][/info]rev")
    nav_parts.append("[info]\\[c][/info]heck")
    nav_parts.append("[info]\\[s][/info]kip")
    nav_parts.append("[info]\\[q][/info]uit")

    nav_text = "  ".join(nav_parts)
    console.print(nav_text)


def render_validation_result(
    success: bool,
    message: str,
    points: int = 0,
    console: Console | None = None,
) -> None:
    """Render the result of a command validation.

    Args:
        success: Whether the validation passed.
        message: Message describing the result.
        points: Points earned (only shown if success).
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    if success:
        console.print(f"[success]✓ {message}[/success]")
        if points > 0:
            console.print(f"[points]+{points} points earned![/points]")
    else:
        console.print(f"[error]✗ {message}[/error]")
        console.print("[hint]Try again, press \\[?] for AI hint, or \\[s] to skip[/hint]")


def render_main_menu(
    chapters: list[int],
    active_session: dict | None,
    chapter_titles: dict[int, str],
    hands_on_mode: bool = True,
    console: Console | None = None,
    due_recall: int = 0,
    start_chapter: int | None = None,
) -> None:
    """Render the main menu.

    Args:
        chapters: List of available chapter numbers.
        active_session: Active session dict or None.
        chapter_titles: Map of chapter number to title.
        hands_on_mode: Whether hands-on mode is enabled.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()

    # Build menu options
    options = []

    if active_session:
        ch = active_session["chapter"]
        section = active_session["section"]
        title = chapter_titles.get(ch, f"Chapter {ch}")
        section_labels = {
            "concepts": "Concepts",
            "practice": "Practice",
            "scenarios": "Debugging Scenarios",
            "quiz": "Quiz",
        }
        section_label = section_labels.get(section, section.capitalize())
        options.append(f"[info]\\[c][/info] Continue {title} → {section_label}")

    if 0 in chapters:
        title_0 = chapter_titles.get(0, "Before Your First Workflow")
        options.append(f"[info]\\[0][/info] [bold green]Start Here:[/bold green] {title_0} [dim](Optional Prerequisites)[/dim]")

    course_chapters = [c for c in chapters if c > 0]
    if course_chapters:
        first_chapter = start_chapter if start_chapter in course_chapters else course_chapters[0]
        first_title = chapter_titles.get(first_chapter, f"Chapter {first_chapter}")
        options.append(f"[info]\\[s][/info] Start Course (Chapter {first_chapter}: {first_title})")
    elif chapters:
        first_chapter = start_chapter if start_chapter in chapters else chapters[0]
        first_title = chapter_titles.get(first_chapter, f"Chapter {first_chapter}")
        options.append(f"[info]\\[s][/info] Start Learning (Chapter {first_chapter}: {first_title})")

    options.append("[info]\\[b][/info] Browse Chapters")
    options.append("[info]\\[v][/info] Review Weak Areas")
    recall_suffix = f" [warning]({due_recall} due)[/warning]" if due_recall else ""
    options.append(f"[info]\\[k][/info] Chapter Recall{recall_suffix}")

    # Hands-on mode toggle with status
    if hands_on_mode:
        hands_on_status = "[success]ON[/success]"
        hands_on_desc = "[dim]workspace practice enabled[/dim]"
    else:
        hands_on_status = "[warning]OFF[/warning]"
        hands_on_desc = "[dim]theory only mode[/dim]"
    options.append(f"[info]\\[h][/info] Hands-On Mode: {hands_on_status} {hands_on_desc}")

    options.append("[info]\\[e][/info] Run CI/CD Environment Doctor")
    options.append("[info]\\[a][/info] Configure AI")
    options.append("[info]\\[r][/info] Reset Progress")
    options.append("[info]\\[q][/info] Quit")

    # Render in a panel
    menu_content = "\n".join(f"  {opt}" for opt in options)

    panel = Panel(
        menu_content,
        title="[chapter]Main Menu[/chapter]",
        title_align="left",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)


def render_continue_prompt(
    chapter: int,
    section: str,
    chapter_title: str,
    console: Console | None = None,
) -> None:
    """Render the continue session prompt.

    Args:
        chapter: Chapter number.
        section: Current section.
        chapter_title: Chapter title.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    section_labels = {
        "concepts": "Concepts",
        "practice": "Command Practice",
        "scenarios": "Debugging Scenarios",
        "quiz": "Quiz",
    }
    section_label = section_labels.get(section, section.capitalize())

    console.print()
    console.print(f"[info]You have an active session:[/info]")
    console.print(f"  Chapter {chapter}: {chapter_title}")
    console.print(f"  Section: {section_label}")
    console.print()
    console.print("[hint]Continue where you left off?[/hint]")
    console.print("  [info]\\[y][/info] Yes, continue")
    console.print("  [info]\\[n][/info] No, show menu")


def render_env_check(
    os_info: Any,
    kubectl_installed: bool,
    cluster_env: Any | None,
    console: Console | None = None,
) -> None:
    """Render environment check results.

    Args:
        os_info: OSInfo object with system details.
        kubectl_installed: Whether kubectl is installed.
        cluster_env: K8sEnvironment object or None.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    console.print("[info]Environment Check[/info]")
    console.print()

    # OS check - always passes
    os_display = os_info.name.capitalize()
    if os_info.is_wsl:
        os_display = "Linux (WSL)"
    console.print(f"  [success]✓[/success] OS: {os_info.system} ({os_display})")

    # kubectl check
    if kubectl_installed:
        console.print("  [success]✓[/success] kubectl: Installed")
    else:
        console.print("  [error]✗[/error] kubectl: Not found")
        return

    # Cluster check
    if cluster_env and cluster_env.is_running:
        console.print(f"  [success]✓[/success] Cluster: {cluster_env.provider} running")
    elif cluster_env:
        console.print(f"  [warning]✗[/warning] Cluster: {cluster_env.provider} not responding")
    else:
        console.print("  [warning]✗[/warning] Cluster: No context configured")


def render_section_transition(
    from_section: str,
    to_section: str,
    chapter_meta: dict,
    console: Console | None = None,
) -> None:
    """Render transition between sections.

    Args:
        from_section: Section just completed.
        to_section: Section about to start.
        chapter_meta: Chapter metadata.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()

    if from_section == "concepts" and to_section == "practice":
        console.print("[success]✓ Concepts Complete![/success]")
        console.print()
        console.print("[info]Ready for Command Practice[/info]")
        console.print("[hint]You'll now practice Git and GitHub Actions commands.[/hint]")
    elif from_section == "practice" and to_section == "scenarios":
        console.print("[success]✓ Practice Complete![/success]")
        console.print()
        console.print("[info]Ready for Debugging Scenarios![/info]")
        console.print("[hint]You'll inspect and repair broken workflow files.[/hint]")
    elif from_section == "practice":
        console.print("[success]✓ Practice Complete![/success]")
    elif from_section == "scenarios":
        console.print("[success]✓ Scenarios Complete![/success]")


def render_chapter_complete(
    chapter_meta: dict,
    total_points: int = 0,
    console: Console | None = None,
    mastered: bool = True,
) -> None:
    """Render chapter completion screen.

    Args:
        chapter_meta: Chapter metadata.
        total_points: Total points earned.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    number = chapter_meta.get("number", "?")
    title = chapter_meta.get("title", "Untitled")

    console.print()
    if mastered:
        console.print("[success]Chapter mastered![/success]")
    else:
        console.print("[warning]Chapter complete as a visit. Some practice or quiz work still needs review.[/warning]")
    console.print(f"[chapter]Chapter {number}: {title}[/chapter]")

    if total_points > 0:
        console.print(f"[points]+{total_points} points earned![/points]")


def render_next_chapter_prompt(
    next_chapter: int,
    next_title: str,
    console: Console | None = None,
) -> None:
    """Render prompt for starting next chapter.

    Args:
        next_chapter: Next chapter number.
        next_title: Next chapter title.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    console.print(f"[info]Next: Chapter {next_chapter} - {next_title}[/info]")
    console.print()
    console.print("  [info]\\[n][/info] Start next chapter")
    console.print("  [info]\\[m][/info] Return to menu")
    console.print("  [info]\\[q][/info] Quit")


def render_command_output(
    output: str,
    console: Console | None = None,
) -> None:
    """Render command output in a styled panel.

    Args:
        output: The command output to display.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    # Preserve the diagnostic tail (for example CI logs and command errors).
    max_lines = 60
    lines = output.strip().split("\n")
    if len(lines) > max_lines:
        head = lines[:10]
        tail = lines[-(max_lines - 10):]
        omitted = len(lines) - len(head) - len(tail)
        display_output = "\n".join(head)
        display_output += f"\n... ({omitted} lines omitted) ..."
        display_output += "\n" + "\n".join(tail)
    else:
        display_output = output.strip()

    if not display_output:
        display_output = "(no output)"

    panel = Panel(
        display_output,
        title="[info]Command Output[/info]",
        title_align="left",
        border_style="dim",
        padding=(0, 1),
    )
    console.print(panel)


def render_hint(
    hint_text: str,
    console: Console | None = None,
) -> None:
    """Render a hint for failed validation.

    Args:
        hint_text: The hint message to display.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    console.print(f"[hint]💡 Hint: {hint_text}[/hint]")


def render_command_prompt(
    hint: str,
    console: Console | None = None,
) -> None:
    """Render the command input prompt with hint.

    Args:
        hint: The command hint to show.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    console.print("[info]Enter your command ('hint' for a clue, 'solution' for an example, 's' skips, 'q' quits):[/info]")
    console.print("[dim]↑/↓ browse suggested and recent commands; ←/→ move the cursor.[/dim]")


# =============================================================================
# Scenario Rendering Functions
# =============================================================================


def render_scenario(
    scenario: dict[str, Any],
    index: int,
    total: int,
    console: Console | None = None,
) -> None:
    """Render a debugging scenario challenge.

    Args:
        scenario: Scenario dictionary with 'title', 'description', 'points'.
        index: The scenario number (1-based).
        total: Total number of scenarios.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    title = scenario.get("title", "Untitled Scenario")
    description = scenario.get("description", "")
    points = scenario.get("points", 0)

    # Create panel title with progress and points
    panel_title = f"[chapter]{index}/{total}[/chapter] 🔧 {title}"
    if points > 0:
        panel_title += f"  [points]+{points} pts[/points]"

    # Render description as markdown
    content = Markdown(description.strip()) if description else ""

    panel = Panel(
        content,
        title=panel_title,
        title_align="left",
        border_style="yellow",
        padding=(0, 1),
        width=min(console.width, 100),
    )
    console.print(panel)


def render_scenario_debrief(scenario: dict[str, Any], console: Console | None = None) -> None:
    """Explain the cause and repair only after a scenario is solved."""
    if console is None:
        console = get_console()
    debrief = scenario.get("debrief", {})
    if debrief.get("cause") and debrief.get("fix"):
        cause_title, fix_title = "Problem", "Resolution"
        cause, fix = debrief["cause"], debrief["fix"]
    else:
        cause_title, fix_title = "Task summary", "Last hint"
        cause = debrief.get("cause") or " ".join(scenario.get("description", "").strip().split("\n\n", 1)[0].split())
        fix = debrief.get("fix") or (scenario.get("hints") or [""])[-1]
    console.print()
    console.print(Text(cause_title, style="bold cyan"))
    console.print(Text(str(cause).strip()))
    if str(fix).strip():
        console.print(Text(fix_title, style="bold green"))
        console.print(Text(str(fix).strip()))


def render_scenario_tools(scenario: dict[str, Any], console: Console | None = None) -> None:
    """Show editing and inspection methods without revealing the repair."""
    if console is None:
        console = get_console()
    console.print("[info]Useful methods[/info]")
    for tool in scenario.get("tools") or [
        "e opens the scenario file in your editor",
        "d shows changes from the starter; v checks your repair",
        "Use the file path in the task when inspecting the workspace",
    ]:
        console.print(Text(f"  • {tool}"))


def render_scenario_deployed(
    scenario: dict[str, Any],
    console: Console | None = None,
) -> None:
    """Render message and preview of prepared scenario workspace.

    Args:
        scenario: Scenario dictionary.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    manifest = scenario.get("manifest", "").strip()
    if manifest:
        console.print()
        syntax = Syntax(manifest, "yaml", theme="monokai", line_numbers=True, word_wrap=True)
        target = scenario.get("solution_validation", {}).get("file", ".github/workflows/ci.yml")
        console.print(Panel(syntax, title=f"[bold cyan]Initial Exercise File: {target}[/bold cyan]", border_style="cyan", padding=(0, 1)))


def render_scenario_hint(
    hint: str,
    hint_number: int,
    total_hints: int,
    penalty: int = 0,
    console: Console | None = None,
) -> None:
    """Render a scenario hint.

    Args:
        hint: The hint text.
        hint_number: Which hint this is (1-based).
        total_hints: Total number of hints available.
        penalty: Points deducted for using this hint.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    console.print(f"[hint]💡 Hint {hint_number}/{total_hints}:[/hint]")
    console.print(f"   {hint}")
    if penalty > 0:
        console.print(f"   [warning](-{penalty} points)[/warning]")


def render_scenario_navigation_help(
    index: int,
    total: int,
    hints_used: int,
    total_hints: int,
    console: Console | None = None,
    show_ai: bool = False,
) -> None:
    """Render unified action toolbar for scenario mode.

    Args:
        index: Current scenario index (1-based).
        total: Total number of scenarios.
        hints_used: Number of hints already used.
        total_hints: Total hints available.
        console: Optional Rich console to use.
        show_ai: Whether to include the AI hint action.
    """
    if console is None:
        console = get_console()

    nav_parts = [
        "[bold cyan]\\[e][/bold cyan] Edit",
        "[bold cyan]\\[d][/bold cyan] Diff",
        "[bold cyan]\\[v][/bold cyan] Verify",
        "[bold cyan]\\[r][/bold cyan] Reset",
        "[bold cyan]\\[t][/bold cyan] Tools",
    ]

    if total_hints > 0:
        remaining = max(0, total_hints - hints_used)
        nav_parts.append(f"[bold cyan]\\[h][/bold cyan] Hint ({remaining} left)")

    if show_ai:
        nav_parts.append("[bold cyan]\\[?][/bold cyan] AI Hint")

    nav_parts.append("[bold cyan]\\[s][/bold cyan] Skip")
    nav_parts.append("[bold cyan]\\[q][/bold cyan] Quit")

    console.print()
    console.print(f"[bold yellow]Actions:[/bold yellow] " + "  ".join(nav_parts))


def render_scenario_result(
    success: bool,
    message: str,
    points: int = 0,
    hints_used: int = 0,
    hint_penalty: int = 0,
    console: Console | None = None,
) -> None:
    """Render the result of a scenario validation.

    Args:
        success: Whether the scenario was solved.
        message: Result message.
        points: Base points for the scenario.
        hints_used: Number of hints used.
        hint_penalty: Points lost per hint.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    if success:
        console.print(f"[success]✓ {message}[/success]")
        final_points = max(0, points - (hints_used * hint_penalty))
        if final_points > 0:
            if hints_used > 0:
                console.print(
                    f"[points]+{final_points} points earned! "
                    f"(base {points} - {hints_used * hint_penalty} hint penalty)[/points]"
                )
            else:
                console.print(f"[points]+{final_points} points earned![/points]")
    else:
        console.print(f"[error]✗ {message}[/error]")
        console.print("[hint]Keep trying! Use 'h' for a hint if you're stuck.[/hint]")


# =============================================================================
# Quiz Rendering Functions
# =============================================================================


def _labeled_options(options: list[str]) -> Table:
    """Keep answer letters aligned while allowing long choices to wrap."""
    table = Table.grid(expand=True, padding=(0, 1))
    table.add_column(width=3, no_wrap=True)
    table.add_column(ratio=1, overflow="fold")
    for index, option in enumerate(options):
        table.add_row(Text(f"{chr(65 + index)}.", style="bold cyan"), Text(str(option)))
    return table


def render_quiz_header(
    passing_score: int = 70,
    total_questions: int = 0,
    console: Console | None = None,
) -> None:
    """Render the quiz header.

    Args:
        passing_score: Percentage required to pass.
        total_questions: Total number of questions.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    console.print("[info]Quiz Time[/info]")
    console.print(f"[hint]Answer {total_questions} questions. Passing score: {passing_score}%[/hint]")
    console.print()


def render_quiz_question(
    question: dict[str, Any],
    index: int,
    total: int,
    console: Console | None = None,
) -> None:
    """Render a quiz question.

    Args:
        question: Question dictionary with 'type', 'question', 'options', etc.
        index: Question number (1-based).
        total: Total number of questions.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    q_type = question.get("type", "multiple_choice")
    q_text = question.get("question", "")
    points = question.get("points", 0)

    # Question header
    panel_title = f"[chapter]Question {index}/{total}[/chapter]"
    difficulty = question.get("difficulty")
    if difficulty:
        panel_title += f"  [hint]{difficulty.title()}[/hint]"
    if points > 0:
        panel_title += f"  [points]+{points} pts[/points]"

    # Build question content based on type
    if q_type == "multiple_choice":
        content = Group(Markdown(q_text), Text(""), _labeled_options(question.get("options", [])))

    elif q_type == "true_false":
        content = Group(Markdown(q_text), Text(""), _labeled_options(["True", "False"]))

    elif q_type == "command_challenge":
        hint = question.get("hint", "")
        content = Group(Markdown(q_text), Text(f"Hint: {hint}", style="hint")) if hint else Markdown(q_text)

    elif q_type == "fill_yaml":
        template = question.get("yaml_template", "")
        content = f"{q_text}\n\n```yaml\n{template}\n```"

    elif q_type == "predict_execution":
        from yaml import safe_dump
        graph = safe_dump({"jobs": question.get("jobs", {})}, sort_keys=False).strip()
        failed = ", ".join(question.get("failed_jobs", [])) or "none"
        content = (f"{q_text}\n\n```yaml\n{graph}\n```\n\n"
                   f"Assume these jobs fail: {failed}. All other runnable jobs succeed.\n"
                   f"List the job IDs with final status **{question.get('target_status')}**.\n\n"
                   "Evidence: simulated dependency model; no workflow ran.")

    elif q_type == "log_diagnosis":
        parts = [
            Markdown(q_text),
            Panel(Text(question.get("log", "").strip()), title="CI log", border_style="dim", padding=(0, 1)),
            Text("Root cause", style="bold cyan"),
            _labeled_options(question.get("cause_options", [])),
        ]
        if question.get("evidence_options"):
            parts.extend((Text("Supporting evidence", style="bold cyan"),
                          _labeled_options(question["evidence_options"])))
        parts.extend((Text("Repair", style="bold cyan"),
                      _labeled_options(question.get("fix_options", [])),
                      Text("Synthetic log; no workflow ran.", style="dim")))
        content = Group(*parts)

    else:
        content = q_text

    panel = Panel(
        Markdown(content) if q_type in ["fill_yaml", "predict_execution"] else content,
        title=panel_title,
        title_align="left",
        border_style="magenta",
        padding=(1, 2),
    )
    console.print(panel)


def render_quiz_input_prompt(
    question_type: str,
    console: Console | None = None,
    option_count: int = 4,
    has_evidence: bool | None = None,
) -> None:
    """Render the quiz answer input prompt appropriate for the question type."""
    if console is None:
        console = get_console()

    console.print()
    if question_type == "multiple_choice":
        letters = [chr(ord("A") + index) for index in range(max(2, option_count))]
        if len(letters) == 2:
            choices = f"{letters[0]} or {letters[1]}"
        else:
            choices = f"{letters[0]}–{letters[-1]}"
        console.print(f"[info]Enter one letter ({choices}) or the option text:[/info]")
    elif question_type == "true_false":
        console.print("[info]Enter A for True or B for False:[/info]")
    elif question_type == "command_challenge":
        console.print("[info]Enter your command:[/info]")
    elif question_type == "fill_yaml":
        console.print("[info]Enter the value to fill in the blank:[/info]")
    elif question_type == "predict_execution":
        console.print("[info]Enter job IDs separated by commas, or 'none':[/info]")
    elif question_type == "log_diagnosis":
        if has_evidence:
            console.print("[info]Enter cause, evidence, repair letters (for example A,B,C):[/info]")
        else:
            console.print("[info]Enter cause letter, repair letter (for example A,C):[/info]")
    else:
        console.print("[info]Enter your answer:[/info]")


def render_quiz_result(
    correct: bool,
    explanation: str = "",
    points: int = 0,
    console: Console | None = None,
) -> None:
    """Render the result of a quiz answer.

    Args:
        correct: Whether the answer was correct.
        explanation: Explanation of the correct answer.
        points: Points earned if correct.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    if correct:
        console.print("[success]✓ Correct![/success]")
        if points > 0:
            console.print(f"[points]+{points} points![/points]")
    else:
        console.print("[error]✗ Incorrect[/error]")

    if explanation:
        console.print()
        console.print(Text(explanation, style="hint"))


def render_quiz_summary(
    score: int,
    max_score: int,
    correct_count: int,
    total_questions: int,
    passed: bool,
    passing_score: int = 70,
    console: Console | None = None,
) -> None:
    """Render the quiz completion summary.

    Args:
        score: Points earned.
        max_score: Maximum possible points.
        correct_count: Number of correct answers.
        total_questions: Total number of questions.
        passed: Whether the quiz was passed.
        passing_score: Required percentage to pass.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    percentage = int((score / max_score) * 100) if max_score > 0 else 0

    console.print()

    if passed:
        console.print("[success]🎉 Quiz Passed![/success]")
    else:
        console.print("[warning]📚 Quiz Not Passed[/warning]")
        console.print(f"[hint]You need {passing_score}% to pass. Review and try again![/hint]")

    console.print()
    console.print(f"Score: [points]{score}/{max_score} points ({percentage}%)[/points]")
    console.print(f"Correct: {correct_count}/{total_questions} questions")


def render_quiz_takeaways(questions: list[dict], console: Console | None = None) -> None:
    """Show every explanation from the completed quiz for review."""
    if console is None:
        console = get_console()
    console.print()
    console.print("[bold]Quiz takeaways[/bold]")
    for number, question in enumerate(questions, 1):
        explanation = question.get("explanation", "").strip()
        if explanation:
            console.print(Text(f"{number}. {explanation}"))


def render_quiz_navigation_help(
    console: Console | None = None,
) -> None:
    """Render navigation help during quiz.

    Args:
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()
    console.print("[hint]? for a hint  •  s to skip  •  q to save and quit[/hint]")


# =============================================================================
# Progress Bar Rendering Functions
# =============================================================================


def format_time_remaining(minutes: int) -> str:
    """Format minutes as human-readable time estimate.

    Args:
        minutes: Number of minutes.

    Returns:
        Formatted string like "~5 min", "~1.5 hours", "~3 hours".
    """
    if minutes <= 0:
        return "Complete"
    elif minutes < 60:
        return f"~{minutes} min"
    elif minutes < 120:
        hours = minutes / 60
        return f"~{hours:.1f} hours"
    else:
        hours = round(minutes / 60)
        return f"~{hours} hours"


def render_course_progress(
    completed_chapters: int,
    total_chapters: int,
    time_remaining_minutes: int,
    console: Console | None = None,
) -> None:
    """Render course-level progress bar with time estimate.

    Args:
        completed_chapters: Number of completed chapters.
        total_chapters: Total chapters in course.
        time_remaining_minutes: Estimated minutes to complete course.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    percentage = int((completed_chapters / total_chapters) * 100) if total_chapters > 0 else 0

    # Create progress bar
    progress_bar = ProgressBar(
        total=total_chapters,
        completed=completed_chapters,
        width=20,
        complete_style="cyan",
        finished_style="bold green",
    )

    # Format time
    time_str = format_time_remaining(time_remaining_minutes)

    # Use Table.grid for inline layout
    table = Table.grid(padding=(0, 1))
    table.add_column()  # Label
    table.add_column()  # Progress bar
    table.add_column()  # Status text

    table.add_row(
        Text("Course path:", style="cyan"),
        progress_bar,
        Text(f"{percentage}% through ({completed_chapters}/{total_chapters} chapters finished)", style="dim"),
    )

    console.print(table)

    if time_remaining_minutes > 0:
        console.print(f"[hint]Estimated time remaining: {time_str}[/hint]")


def render_chapter_progress(
    current_section: str,
    time_remaining_minutes: int,
    console: Console | None = None,
) -> None:
    """Render chapter-level progress bar with time estimate.

    Args:
        current_section: Current section name (concepts, practice, scenarios, quiz, completed).
        time_remaining_minutes: Estimated minutes to complete chapter.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    # Map sections to completion level (0-4)
    section_order = ["concepts", "practice", "scenarios", "quiz", "completed"]
    try:
        completed = section_order.index(current_section)
    except ValueError:
        completed = 0

    total = 4  # Total sections

    percentage = int((completed / total) * 100)

    # Create progress bar
    progress_bar = ProgressBar(
        total=total,
        completed=completed,
        width=16,
        complete_style="green",
        finished_style="bold green",
    )

    # Format time
    time_str = format_time_remaining(time_remaining_minutes)

    # Get current section display name
    section_display = {
        "concepts": "Concepts",
        "practice": "Practice",
        "scenarios": "Scenarios",
        "quiz": "Quiz",
        "completed": "Complete",
    }.get(current_section, current_section.capitalize())

    # Use Table.grid for inline layout
    table = Table.grid(padding=(0, 1))
    table.add_column()  # Label
    table.add_column()  # Progress bar
    table.add_column()  # Status text

    table.add_row(
        Text("Chapter path:", style="green"),
        progress_bar,
        Text(f"{percentage}% through ({section_display})", style="dim"),
    )

    console.print(table)

    if time_remaining_minutes > 0 and current_section != "completed":
        console.print(f"[hint]Estimated: {time_str}[/hint]")


# ==================== Gamification Renderers ====================


def render_player_status(
    total_score: int,
    level: int,
    level_name: str,
    progress_to_next: tuple[int, int],
    streak_current: int,
    streak_longest: int,
    console: Console | None = None,
) -> None:
    """Render player gamification status panel with emojis.

    Shows level, score, progress to next level, and streak.

    Args:
        total_score: Total accumulated score.
        level: Current level number (1-12).
        level_name: Current level name.
        progress_to_next: Tuple of (points_earned_towards_next, points_needed).
        streak_current: Current streak in days.
        streak_longest: Longest streak ever.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    current_towards, needed_for_next = progress_to_next

    # Build level and streak line with emojis
    level_text = f"⭐ Level {level}: {level_name}"

    # Format streak with fire emoji
    if streak_current > 0:
        streak_text = f"🔥 {streak_current}-day streak"
    else:
        streak_text = "No streak"

    # Score line with emoji
    score_text = f"💰 Score: {total_score:,} pts"

    try:
        from actionspath.utils.progress import get_completed_labs
        completed_labs = get_completed_labs()
        labs_text = f"👑 Boss Labs: {len(completed_labs)}/6 cleared"
    except Exception:
        labs_text = ""

    # Progress bar to next level
    if needed_for_next > 0:
        progress_bar = ProgressBar(
            total=needed_for_next,
            completed=current_towards,
            width=20,
            complete_style="yellow",
            finished_style="bold yellow",
        )
        progress_text = f"{current_towards}/{needed_for_next} to Level {level + 1}"
    else:
        # Max level reached
        progress_bar = ProgressBar(
            total=1,
            completed=1,
            width=20,
            complete_style="bold magenta",
            finished_style="bold magenta",
        )
        progress_text = "🏆 MAX LEVEL"

    # Build the content
    content = Table.grid(padding=(0, 2))
    content.add_column()
    content.add_column(justify="right")

    # Row 1: Level and Streak
    content.add_row(
        Text(level_text, style="bold yellow"),
        Text(streak_text, style="cyan"),
    )

    # Row 2: Score and Boss Labs
    content.add_row(
        Text(score_text, style="dim"),
        Text(labs_text, style="bold magenta" if completed_labs else "dim"),
    )

    # Row 3: Progress bar
    progress_table = Table.grid(padding=(0, 1))
    progress_table.add_column()
    progress_table.add_column()
    progress_table.add_row(progress_bar, Text(progress_text, style="dim"))

    content.add_row(progress_table, Text(""))

    panel = Panel(
        content,
        border_style="yellow",
        padding=(0, 1),
    )
    console.print(panel)


def render_level_up_celebration(
    new_level: int,
    level_name: str,
    total_score: int,
    console: Console | None = None,
) -> None:
    """Render level-up celebration screen with ASCII art and social sharing.

    Args:
        new_level: New level number reached.
        level_name: New level name.
        total_score: Current total score.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    from actionspath.gamification.ascii_art import LEVEL_UP_ART
    from actionspath.gamification.sharing import GITHUB_URL, HASHTAGS

    # Build the celebration content
    content = Text()

    # Header with emojis
    content.append("\n     🎉🎉🎉   LEVEL UP!   🎉🎉🎉\n", style="bold yellow")

    # ASCII Art
    content.append(LEVEL_UP_ART, style="yellow")

    # Level achievement with emojis
    content.append(f"\n     🏆 You are now a {level_name}! 🏆\n", style="bold cyan")
    content.append(f"                ⭐ Level {new_level} ⭐\n", style="yellow")

    # Separator
    content.append("\n  ─────────────────────────────────────────────────\n\n", style="dim")

    # Share prompt
    content.append("  📢 Share your achievement with friends!\n\n", style="")

    # Share message preview
    share_preview = (
        f'  "🚀 I just reached {level_name} (Level {new_level}) on ActionsPath!\n'
        f'   ActionsPath teaches CI/CD interactively in your terminal.\n'
        f'   Try it: {GITHUB_URL}\n'
        f'   {HASHTAGS}"\n\n'
    )
    content.append(share_preview, style="italic dim")

    # Share options with emojis
    content.append("  [x] 🐦 Share on X (Twitter)\n", style="cyan")
    content.append("  [l] 💼 Share on LinkedIn\n", style="cyan")
    content.append("  [i] 📸 Share on Instagram (copies to clipboard)\n", style="cyan")
    content.append("  [Enter] Continue\n", style="dim")

    panel = Panel(
        content,
        title="[bold yellow]🎉 Congratulations! 🎉[/bold yellow]",
        border_style="yellow",
        padding=(1, 2),
    )
    console.print(panel)


def render_streak_milestone(
    streak_days: int,
    console: Console | None = None,
) -> None:
    """Render streak milestone celebration with ASCII art and social sharing.

    Args:
        streak_days: Number of days in the streak (7, 14, 30, etc.).
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    from actionspath.gamification.ascii_art import STREAK_ART
    from actionspath.gamification.sharing import GITHUB_URL, STREAK_HASHTAGS

    content = Text()

    # Header with emojis
    content.append("\n     🔥🔥🔥   STREAK MILESTONE!   🔥🔥🔥\n", style="bold cyan")

    # ASCII Art
    content.append(STREAK_ART, style="cyan")

    # Streak achievement with emojis
    content.append(f"\n              🔥 {streak_days}-DAY STREAK! 🔥\n", style="bold yellow")

    # Motivational message
    content.append(f"\n  Amazing dedication! You've been learning for {streak_days} days straight!\n", style="")
    content.append("        Keep it up - consistency is the key to mastery!\n", style="dim")

    # Separator
    content.append("\n  ─────────────────────────────────────────────────\n\n", style="dim")

    # Share prompt
    content.append("  📢 Share your streak with friends!\n\n", style="")

    # Share message preview
    share_preview = (
        f'  "🔥 I\'m on a {streak_days}-day learning streak on ActionsPath!\n'
        f'   ActionsPath teaches CI/CD interactively in your terminal.\n'
        f'   Join me: {GITHUB_URL}\n'
        f'   {STREAK_HASHTAGS}"\n\n'
    )
    content.append(share_preview, style="italic dim")

    # Share options with emojis
    content.append("  [x] 🐦 Share on X (Twitter)\n", style="cyan")
    content.append("  [l] 💼 Share on LinkedIn\n", style="cyan")
    content.append("  [i] 📸 Share on Instagram (copies to clipboard)\n", style="cyan")
    content.append("  [Enter] Continue\n", style="dim")

    panel = Panel(
        content,
        title="[bold cyan]🔥 Streak Milestone! 🔥[/bold cyan]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)


def render_score_gained(
    points: int,
    new_total: int,
    console: Console | None = None,
) -> None:
    """Render points earned notification.

    Args:
        points: Points earned.
        new_total: New total score.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print(f"[points]+{points} points![/points] Total: {new_total:,} pts")


# ==================== Hands-On Mode Renderers ====================


def render_hands_on_choice(
    console: Console | None = None,
) -> None:
    """Render first-run prompt asking user to choose hands-on or theory-only mode.

    Args:
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    content = Text()

    content.append("How would you like to learn?\n\n", style="")

    # Option 1: Full Experience
    content.append("  [1] Full Experience ", style="bold cyan")
    content.append("(Recommended)\n", style="dim")
    content.append("      Learn concepts + hands-on practice in local Git workspaces\n", style="")
    content.append("      Requires: git, gh (optional: actionlint, act)\n\n", style="dim")

    # Option 2: Theory Only
    content.append("  [2] Theory Only\n", style="bold cyan")
    content.append("      Learn concepts and take quizzes\n", style="")
    content.append("      No local git workspace changes needed\n", style="")
    content.append("      You can enable hands-on mode later from the main menu\n", style="dim")

    panel = Panel(
        content,
        title="[bold cyan]Welcome to ActionsPath![/bold cyan]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(panel)


def render_hands_on_status(
    enabled: bool,
    console: Console | None = None,
) -> None:
    """Render current hands-on mode status for main menu.

    Args:
        enabled: Whether hands-on mode is enabled.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    if enabled:
        status = "[success]ON[/success]"
        description = "Practice GitHub Actions in local Git workspaces"
    else:
        status = "[warning]OFF[/warning]"
        description = "Theory mode - enable to practice in workspaces"

    console.print(f"[info]\\[h][/info] Hands-On Mode: {status}")
    console.print(f"      [dim]{description}[/dim]")


def render_hands_on_skip_message(
    section: str,
    console: Console | None = None,
) -> None:
    """Render message when skipping practice/scenarios in theory mode.

    Args:
        section: The section being skipped ("practice" or "scenarios").
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    section_display = "Practice" if section == "practice" else "Scenarios"

    console.print()
    console.print(f"[dim]Skipping {section_display} (Theory mode)[/dim]")
    console.print("[dim]Enable hands-on mode from main menu \\[h] to practice in local workspaces[/dim]")
    console.print()


def render_hands_on_toggle_menu(
    current_mode: bool,
    console: Console | None = None,
) -> None:
    """Render the hands-on mode toggle menu.

    Args:
        current_mode: Current hands-on mode setting.
        console: Optional Rich console to use.
    """
    if console is None:
        console = get_console()

    console.print()

    if current_mode:
        console.print("Hands-On Mode is currently: [success]ENABLED[/success]")
        console.print("[dim]Practice runs local commands; scenarios edit local workflow files.[/dim]")
    else:
        console.print("Hands-On Mode is currently: [warning]DISABLED[/warning]")
        console.print("[dim]Practice and Scenarios will be skipped[/dim]")

    console.print()
    console.print("[info]What would you like to do?[/info]")
    console.print("  [info]\\[t][/info] Toggle hands-on mode")
    console.print("  [info]\\[b][/info] Back to main menu")
