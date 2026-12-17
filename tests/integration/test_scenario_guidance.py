"""Scenario guidance stays separate from the post-solve explanation."""

from io import StringIO

from rich.console import Console

from actionspath.content import load_chapter, render_scenario, render_scenario_debrief, render_scenario_tools


def test_workflow_scenario_tools_and_debrief():
    scenario = load_chapter(3)["scenarios"][0]
    output = StringIO()
    console = Console(file=output, width=80, color_system=None)
    render_scenario(scenario, 1, 2, console)
    task = output.getvalue()
    assert "e opens the workflow" not in task
    assert "Resolution" not in task
    render_scenario_tools(scenario, console)
    assert "e opens the workflow" in output.getvalue()

    render_scenario_debrief(scenario, console)
    assert "neither run nor uses" in output.getvalue()
    assert "Resolution" in output.getvalue()
