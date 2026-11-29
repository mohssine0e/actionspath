"""Workflow and YAML validation for GitHub Actions and CI/CD pipelines.

Validates:
1. YAML syntax using ruamel.yaml.
2. GitHub Actions workflow structure (triggers, jobs, steps).
3. Job dependency graphs and DAG cycles (topological sorting).
4. External actionlint execution if installed.
"""

from __future__ import annotations

import os
import fnmatch
import re
import shlex
import shutil
import subprocess
import tempfile
from collections import defaultdict, deque
from dataclasses import dataclass, field
from io import StringIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError


@dataclass
class ValidationResult:
    """Result of a validation check."""

    success: bool
    message: str
    output: str = ""
    errors: List[str] = field(default_factory=list)


def _load_yaml(content_or_path: Union[str, Path]) -> Tuple[Optional[Any], Optional[str]]:
    """Parse YAML content using ruamel.yaml.

    Returns:
        Tuple of (parsed_data, error_message).
    """
    yaml = YAML(typ="safe")
    text = ""
    if isinstance(content_or_path, Path) or (
        isinstance(content_or_path, str) and "\n" not in content_or_path and Path(content_or_path).is_file()
    ):
        file_path = Path(content_or_path)
        if not file_path.exists():
            return None, f"File not found: {file_path}"
        try:
            text = file_path.read_text(encoding="utf-8")
        except Exception as e:
            return None, f"Could not read file {file_path}: {e}"
    else:
        text = str(content_or_path)

    if not text.strip():
        return None, "Workflow content is empty"

    try:
        data = yaml.load(text)
        return data, None
    except YAMLError as e:
        error_msg = str(e)
        if hasattr(e, "problem_mark") and e.problem_mark:
            line = e.problem_mark.line + 1
            col = e.problem_mark.column + 1
            error_msg = f"Line {line}, Column {col}: {e.problem or 'Syntax error'}"
        return None, error_msg


def validate_yaml_syntax(content_or_path: Union[str, Path]) -> ValidationResult:
    """Validate YAML syntax for a workflow file or content string.

    Args:
        content_or_path: File path or raw YAML string.

    Returns:
        ValidationResult indicating syntax validity.
    """
    data, error = _load_yaml(content_or_path)
    if error:
        return ValidationResult(
            success=False,
            message=f"Invalid YAML syntax: {error}",
            output=error,
            errors=[error],
        )

    return ValidationResult(
        success=True,
        message="YAML syntax is valid",
        output="YAML parsed successfully",
    )


def validate_workflow_structure(content_or_path: Union[str, Path, Dict[str, Any]]) -> ValidationResult:
    """Validate GitHub Actions workflow schema and essential keys.

    Checks:
    - Root is a mapping/dict.
    - Workflow trigger 'on' is defined (or boolean True in YAML 1.1).
    - 'jobs' section is defined and is a non-empty mapping.
    - Each job has 'runs-on' or 'uses' (for reusable workflows).
    - If steps are defined, each step is a list of mapping items.
    """
    if isinstance(content_or_path, dict):
        data = content_or_path
    else:
        data, error = _load_yaml(content_or_path)
        if error:
            return ValidationResult(
                success=False,
                message=f"Workflow structure check failed: {error}",
                output=error,
                errors=[error],
            )

    if not isinstance(data, dict):
        msg = f"Root of workflow must be a mapping/dictionary, got {type(data).__name__}"
        return ValidationResult(success=False, message=msg, errors=[msg])

    errors: List[str] = []

    # GitHub rejects include and ignore filters on the same event.
    triggers = data.get("on", data.get(True, {}))
    if isinstance(triggers, dict):
        for event_name, event in triggers.items():
            if isinstance(event, dict):
                for field_name in ("paths", "branches", "tags"):
                    if field_name in event and f"{field_name}-ignore" in event:
                        errors.append(f"Event '{event_name}' cannot combine {field_name} and {field_name}-ignore.")

    # 1. Trigger validation: 'on' key (in some YAML parsers 'on' without quotes becomes True)
    has_trigger = "on" in data or True in data or "true" in data
    if not has_trigger:
        errors.append("Missing required trigger 'on'. Workflows must declare an event trigger.")

    # 2. Jobs section
    if "jobs" not in data:
        errors.append("Missing required 'jobs' section.")
    elif not isinstance(data["jobs"], dict):
        errors.append(f"'jobs' must be a mapping of job_id -> job_definition, got {type(data['jobs']).__name__}.")
    elif len(data["jobs"]) == 0:
        errors.append("'jobs' section must contain at least one job.")
    else:
        # Validate individual jobs
        for job_id, job in data["jobs"].items():
            if not isinstance(job, dict):
                errors.append(f"Job '{job_id}' must be a dictionary, got {type(job).__name__}.")
                continue

            # Must have runs-on or uses (reusable workflow)
            has_runner = "runs-on" in job or "uses" in job
            if not has_runner:
                errors.append(f"Job '{job_id}' must specify 'runs-on' (e.g. ubuntu-latest) or 'uses' (reusable workflow).")

            # Validate steps if present
            if "steps" in job:
                steps = job["steps"]
                if not isinstance(steps, list):
                    errors.append(f"Job '{job_id}' steps must be a list, got {type(steps).__name__}.")
                else:
                    for idx, step in enumerate(steps):
                        if not isinstance(step, dict):
                            errors.append(f"Job '{job_id}' step #{idx+1} must be a dictionary.")
                        elif "uses" not in step and "run" not in step:
                            errors.append(f"Job '{job_id}' step #{idx+1} must define either 'uses' or 'run'.")

    if errors:
        return ValidationResult(
            success=False,
            message=f"Workflow structure validation failed with {len(errors)} error(s)",
            output="\n".join(errors),
            errors=errors,
        )

    return ValidationResult(
        success=True,
        message="Workflow structure is valid",
        output=f"Workflow contains {len(data.get('jobs', {}))} valid job(s)",
    )


def validate_job_dependencies(content_or_path: Union[str, Path, Dict[str, Any]]) -> ValidationResult:
    """Validate job dependency DAG and detect circular dependencies.

    Checks:
    - All job names listed in 'needs' exist in 'jobs'.
    - No circular dependencies exist in the job graph.
    """
    if isinstance(content_or_path, dict):
        data = content_or_path
    else:
        data, error = _load_yaml(content_or_path)
        if error:
            return ValidationResult(
                success=False,
                message=f"Dependency check failed: {error}",
                output=error,
                errors=[error],
            )

    if not isinstance(data, dict) or "jobs" not in data or not isinstance(data["jobs"], dict):
        return ValidationResult(
            success=False,
            message="No valid 'jobs' found to validate dependencies",
            errors=["No valid 'jobs' mapping in workflow"],
        )

    jobs = data["jobs"]
    all_job_ids = set(jobs.keys())
    adj_list: Dict[str, List[str]] = defaultdict(list)
    in_degree: Dict[str, int] = {j: 0 for j in all_job_ids}
    errors: List[str] = []

    for job_id, job_def in jobs.items():
        if not isinstance(job_def, dict):
            continue
        needs = job_def.get("needs", [])
        if isinstance(needs, str):
            dependencies = [needs]
        elif isinstance(needs, list):
            dependencies = [str(n) for n in needs]
        else:
            errors.append(f"Job '{job_id}' has invalid 'needs' specification of type {type(needs).__name__}")
            dependencies = []

        for dep in dependencies:
            if dep not in all_job_ids:
                errors.append(f"Job '{job_id}' depends on undefined job '{dep}' in 'needs'")
            else:
                adj_list[dep].append(job_id)
                in_degree[job_id] += 1

    if errors:
        return ValidationResult(
            success=False,
            message=f"Job dependency errors found: {len(errors)} error(s)",
            output="\n".join(errors),
            errors=errors,
        )

    # Topological sort (Kahn's algorithm) to detect cycles
    queue = deque([j for j, deg in in_degree.items() if deg == 0])
    visited_count = 0
    execution_order: List[str] = []

    while queue:
        node = queue.popleft()
        visited_count += 1
        execution_order.append(node)
        for neighbor in adj_list[node]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    if visited_count < len(all_job_ids):
        # Find remaining nodes with in_degree > 0
        cycle_nodes = [j for j, deg in in_degree.items() if deg > 0]
        msg = f"Circular dependency detected in jobs: {', '.join(cycle_nodes)}"
        return ValidationResult(
            success=False,
            message=msg,
            output=msg,
            errors=[msg],
        )

    order_str = " -> ".join(execution_order)
    return ValidationResult(
        success=True,
        message="Job dependencies are valid (no circular dependencies)",
        output=f"Resolved execution order: {order_str}",
    )


def check_actionlint_installed() -> bool:
    """Check if actionlint is installed and available in PATH."""
    return shutil.which("actionlint") is not None


def run_actionlint(
    content_or_path: Union[str, Path],
    cwd: Optional[Path] = None,
) -> ValidationResult:
    """Run actionlint against a workflow file or content string."""
    if not check_actionlint_installed():
        return ValidationResult(
            success=True,
            message="actionlint is not installed (skipping external linting)",
            output="actionlint not found in PATH",
        )

    temp_file: Optional[Path] = None
    target_path: Path

    if isinstance(content_or_path, Path) and content_or_path.is_file():
        target_path = content_or_path
    elif isinstance(content_or_path, str) and "\n" not in content_or_path and Path(content_or_path).is_file():
        target_path = Path(content_or_path)
    else:
        # Create temp file in a fake .github/workflows directory for actionlint rules
        tmp_dir = Path(tempfile.mkdtemp(prefix="actionspath_actionlint_"))
        wf_dir = tmp_dir / ".github" / "workflows"
        wf_dir.mkdir(parents=True, exist_ok=True)
        target_path = wf_dir / "workflow.yml"
        target_path.write_text(str(content_or_path), encoding="utf-8")
        temp_file = target_path

    try:
        run_cwd = cwd or target_path.parent
        res = subprocess.run(
            ["actionlint", "-oneline", str(target_path)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            cwd=run_cwd,
            timeout=15,
        )

        output = (res.stdout + res.stderr).strip()
        if res.returncode != 0:
            lines = [line.strip() for line in output.splitlines() if line.strip()]
            return ValidationResult(
                success=False,
                message=f"actionlint detected {len(lines)} issue(s)",
                output=output,
                errors=lines,
            )

        return ValidationResult(
            success=True,
            message="actionlint passed with 0 issues",
            output=output or "actionlint OK",
        )
    except Exception as e:
        return ValidationResult(
            success=False,
            message=f"actionlint execution failed: {e}",
            output=str(e),
            errors=[str(e)],
        )
    finally:
        if temp_file and temp_file.exists():
            shutil.rmtree(temp_file.parent.parent.parent, ignore_errors=True)


def validate_workflow(
    content_or_path: Union[str, Path],
    workspace_path: Optional[Path] = None,
) -> ValidationResult:
    """Run full validation pipeline on a GitHub Actions workflow.

    Pipeline:
    1. YAML Syntax Check
    2. Workflow Schema / Structure Check
    3. Job Dependency / Cycle Check
    4. actionlint (if available)
    """
    # 1. YAML Syntax
    syntax_res = validate_yaml_syntax(content_or_path)
    if not syntax_res.success:
        return syntax_res

    # 2. Workflow Structure
    struct_res = validate_workflow_structure(content_or_path)
    if not struct_res.success:
        return struct_res

    # 3. Job Dependencies
    dep_res = validate_job_dependencies(content_or_path)
    if not dep_res.success:
        return dep_res

    # 4. actionlint
    lint_available = check_actionlint_installed()
    if lint_available:
        lint_res = run_actionlint(content_or_path, cwd=workspace_path)
        if not lint_res.success:
            return lint_res

    return ValidationResult(
        success=True,
        message=f"Local checks passed (YAML, structure, dependencies{', actionlint' if lint_available else ''}); workflow was not run on GitHub",
        output=f"{struct_res.output}\n{dep_res.output}",
    )


def sanitize_command(command: str) -> Tuple[bool, str, Optional[str]]:
    """Sanitize learner command to prevent terminal hangs on interactive tools.

    Returns:
        Tuple of (is_safe: bool, sanitized_cmd: str, error_message: Optional[str])
    """
    cmd = command.strip()
    if not cmd:
        return True, cmd, None

    # Block interactive TTY flags (-it, -ti, --interactive)
    if re.search(r"(?:^|\s)(-it|-ti|--interactive)(?:\s|$)", cmd):
        return (
            False,
            cmd,
            "Interactive mode (-it) is not supported in command evaluation. Run non-interactively without -it.",
        )

    # Block direct editor invocations that hijack terminal
    first_token = cmd.split()[0].lower()
    if first_token in ("nano", "vim", "vi", "emacs", "code"):
        return (
            False,
            cmd,
            f"Direct editor '{first_token}' is blocked. Use the [e] option to open files in your editor.",
        )

    # Block bare commands that wait indefinitely for stdin
    if cmd in ("cat", "grep", "sed", "awk"):
        return (
            False,
            cmd,
            f"Command '{cmd}' requires arguments or file paths. It cannot read interactive keyboard input.",
        )

    # Block infinite streaming commands
    if re.search(r"(?:^|\s)tail\s+(-f|-F|--follow)(?:\s|$)", cmd):
        return (
            False,
            cmd,
            "Continuous follow ('tail -f') is blocked. Use 'tail -n 20 <file>' to view recent output.",
        )
    if first_token in ("watch", "top", "htop"):
        return (
            False,
            cmd,
            f"Interactive viewer '{first_token}' is not supported. Run commands directly.",
        )

    return True, cmd, None


def execute_command(command: str, timeout: int = 10, cwd: Optional[Path | str] = None) -> ValidationResult:
    """Execute a user-provided command safely with stdin isolation and hang protection."""
    is_safe, sanitized, error_msg = sanitize_command(command)
    if not is_safe:
        return ValidationResult(
            success=False,
            message=error_msg or "Unsafe command blocked",
            output=error_msg or "",
            errors=[error_msg or "Blocked interactive command"],
        )

    try:
        result = subprocess.run(
            sanitized,
            shell=True,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
        )
        output = result.stdout + result.stderr

        if result.returncode != 0:
            return ValidationResult(
                success=False,
                message=f"Command exited with code {result.returncode}",
                output=output,
                errors=[f"Exit code {result.returncode}"],
            )

        return ValidationResult(
            success=True,
            message="Command executed successfully",
            output=output,
        )
    except subprocess.TimeoutExpired:
        return ValidationResult(
            success=False,
            message=f"Command timed out after {timeout} seconds",
            errors=["Timeout expired"],
        )
    except KeyboardInterrupt:
        return ValidationResult(
            success=False,
            message="Command cancelled",
            errors=["Cancelled by learner"],
        )
    except Exception as e:
        return ValidationResult(
            success=False,
            message=f"Error executing command: {e}",
            errors=[str(e)],
        )


def validate_output(output: str, expected_contains: Optional[str] = None) -> bool:
    """Check if output contains expected text (case-insensitive)."""
    if expected_contains and expected_contains.lower() not in output.lower():
        return False
    return True


def validate_practice_attempt(command: str, result: ValidationResult, spec: Dict[str, Any]) -> bool:
    """Check the requested command family and its observable result."""
    if not result.success:
        return False
    command_regex = spec.get("command_regex")
    if command_regex:
        if not re.fullmatch(command_regex, command.strip(), flags=re.IGNORECASE):
            return False
    elif spec.get("command"):
        try:
            expected_root = shlex.split(spec["command"])[0]
            actual_root = shlex.split(command)[0]
        except (ValueError, IndexError):
            return False
        if Path(actual_root).name != Path(expected_root).name:
            return False
    expected = spec.get("expected_contains")
    if expected and expected.lower() not in result.output.lower():
        return False
    output_regex = spec.get("output_regex")
    if output_regex and not re.search(output_regex, result.output):
        return False
    return True


def validate_practice_decision(answer: str, spec: Dict[str, Any]) -> bool:
    """Grade a practice choice without executing learner text."""
    options = spec.get("options", [])
    if not isinstance(options, list) or spec.get("correct") not in options:
        return False
    choice = answer.strip().upper()
    if len(choice) != 1 or choice not in "ABCD":
        return False
    index = ord(choice) - ord("A")
    return index < len(options) and options[index] == spec["correct"]


def is_reviewed_practice_command(command: str, spec: Dict[str, Any], hint: str) -> bool:
    """Gate a practice command before it reaches the local shell.

    Authored compound examples are allowed exactly as shown. Alternative answers
    are limited to simple, non-shell commands that match the task's contract.
    This is a narrow guard for the practice UI, not a host sandbox.
    """
    candidate = command.strip()
    if not candidate or "\n" in candidate or "\r" in candidate:
        return False
    if hint and candidate == hint.strip():
        return True
    if any(character in candidate for character in ";&|><`$\\"):
        return False
    try:
        parts = shlex.split(candidate)
        expected = shlex.split(hint or spec.get("command", ""))
    except ValueError:
        return False
    if not parts or not expected or Path(parts[0]).name != Path(expected[0]).name:
        return False
    command_regex = spec.get("command_regex")
    if command_regex:
        return re.fullmatch(command_regex, candidate, flags=re.IGNORECASE) is not None
    # Echo is used for synthetic strings in the existing course. Its arguments
    # may differ, but shell operators and substitutions are already rejected.
    if Path(parts[0]).name == "echo":
        return True
    return parts == expected


def is_reviewed_scenario_command(command: str, workspace: Path) -> bool:
    """Allow only local inspection commands in the built-in scenario prompt."""
    if not command.strip() or any(character in command for character in "\r\n;&|><`$\\"):
        return False
    try:
        parts = shlex.split(command)
    except ValueError:
        return False
    if parts in (["pwd"], ["git", "status"], ["git", "status", "-s"],
                 ["git", "status", "--short"], ["git", "diff"], ["git", "log", "-n", "1", "--oneline"]):
        return True
    if not parts or parts[0] not in ("cat", "ls", "actionlint"):
        return False
    if parts[0] == "cat" and len(parts) != 2:
        return False
    if parts[0] == "actionlint" and len(parts) != 2:
        return False
    paths = parts[1:]
    if parts[0] == "ls" and paths and paths[0] in ("-l", "-la", "-a"):
        paths = paths[1:]
    if len(paths) > 1:
        return False
    if not paths:
        return parts[0] == "ls"
    path = Path(paths[0])
    return (not path.is_absolute() and not paths[0].startswith("-")
            and (workspace / path).resolve().is_relative_to(workspace.resolve()))


# ---------------------------------------------------------------------------
# Command and Generic Spec Validation Helpers (CLI & Scenario runner support)
# ---------------------------------------------------------------------------


def validate_command_output(
    command: str,
    expected_contains: Optional[str] = None,
    expected_not_contains: Optional[str] = None,
    timeout: int = 10,
    cwd: Optional[Path | str] = None,
) -> ValidationResult:
    """Run a shell command and validate its output safely.

    Args:
        command: Shell command string.
        expected_contains: Substring that must appear in stdout/stderr.
        expected_not_contains: Substring that must NOT appear in stdout/stderr.
        timeout: Timeout in seconds.
        cwd: Working directory.
    """
    is_safe, sanitized, error_msg = sanitize_command(command)
    if not is_safe:
        return ValidationResult(
            success=False,
            message=error_msg or "Unsafe command blocked",
            output=error_msg or "",
            errors=[error_msg or "Blocked interactive command"],
        )

    try:
        result = subprocess.run(
            sanitized,
            shell=True,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
        )
        output = result.stdout + result.stderr

        if result.returncode != 0:
            return ValidationResult(
                success=False,
                message=f"Command failed with exit code {result.returncode}",
                output=output,
                errors=[f"Exit code {result.returncode}"],
            )

        if expected_contains and expected_contains not in output:
            return ValidationResult(
                success=False,
                message=f"Expected '{expected_contains}' not found in output",
                output=output,
                errors=[f"Expected '{expected_contains}' missing"],
            )

        if expected_not_contains and expected_not_contains in output:
            return ValidationResult(
                success=False,
                message=f"Unexpected '{expected_not_contains}' found in output",
                output=output,
                errors=[f"Found unexpected text '{expected_not_contains}'"],
            )

        return ValidationResult(
            success=True,
            message="Command output verified successfully",
            output=output,
        )
    except subprocess.TimeoutExpired:
        return ValidationResult(
            success=False,
            message=f"Command timed out after {timeout} seconds",
            errors=["Timeout expired"],
        )
    except Exception as e:
        return ValidationResult(
            success=False,
            message=f"Command execution error: {e}",
            errors=[str(e)],
        )


# ---------------------------------------------------------------------------
# Semantic Scenario Assertions (Layer 2 verification)
# ---------------------------------------------------------------------------


def resolve_yaml_path(data: Any, path: str) -> Tuple[Any, bool]:
    """Traverse dot-separated path in nested dict/list structures.

    Returns:
        Tuple of (target_value, exists: bool)
    """
    if not path:
        return data, True

    current = data
    parts = path.split(".")
    for part in parts:
        if isinstance(current, dict):
            if part in current:
                current = current[part]
            else:
                return None, False
        elif isinstance(current, list):
            try:
                idx = int(part)
                if 0 <= idx < len(current):
                    current = current[idx]
                else:
                    return None, False
            except ValueError:
                return None, False
        else:
            return None, False

    return current, True


def check_yaml_assertion(
    workflow_data: Dict[str, Any],
    assertion: Dict[str, Any],
) -> Tuple[bool, str]:
    """Check a semantic assertion against parsed workflow YAML data.

    Supported assertion rules:
    - path: Dot-separated path in YAML
    - equals: Value must exactly equal
    - contains: Target (list/dict/str) must contain specified item(s)
    - not_contains: Target must not contain item(s)
    - exists: Boolean whether path must exist
    - has_step_using: In a steps list, at least one step uses action pattern
    - has_step_with_run: In a steps list, at least one step run contains text
    """
    path = assertion.get("path", "")
    val, exists = resolve_yaml_path(workflow_data, path)

    # 1. Existence / Absence check
    if assertion.get("absent") is True or ("exists" in assertion and not assertion["exists"]):
        if exists:
            return False, f"Path '{path}' must not be present in workflow."
        return True, f"Path '{path}' is absent as expected."

    if "exists" in assertion and assertion["exists"] and not exists:
        return False, f"Required path '{path}' does not exist in workflow."

    if not exists:
        return False, f"Path '{path}' not found in workflow."

    # 2. Exact equality check
    if "equals" in assertion or "value" in assertion:
        expected = assertion["equals"] if "equals" in assertion else assertion["value"]
        if val != expected:
            return False, f"At '{path}': expected {expected!r}, got {val!r}."

    # Regex pattern check
    if "matches_regex" in assertion:
        pattern = assertion["matches_regex"]
        if not re.search(pattern, str(val)):
            return False, f"At '{path}': value {val!r} does not match required pattern {pattern!r}."

    # 3. Contains check
    if "contains" in assertion:
        expected_items = assertion["contains"]
        if not isinstance(expected_items, list):
            expected_items = [expected_items]

        if isinstance(val, list):
            for item in expected_items:
                if item not in val:
                    return False, f"At '{path}': missing required item {item!r} in {val!r}."
        elif isinstance(val, dict):
            for item in expected_items:
                if item not in val:
                    return False, f"At '{path}': missing required key {item!r} in {list(val.keys())!r}."
        elif isinstance(val, str):
            for item in expected_items:
                if str(item).lower() not in val.lower():
                    return False, f"At '{path}': expected string to contain {item!r}."
        else:
            return False, f"At '{path}': cannot check 'contains' on type {type(val).__name__}."

    if "paths_include_exclude" in assertion:
        rule = assertion["paths_include_exclude"]
        if not isinstance(val, list):
            return False, f"At '{path}': expected a list of path patterns."
        included = rule.get("include", [])
        negative = "!" + str(rule.get("exclude", ""))
        if any(item not in val for item in included) or negative not in val:
            return False, f"At '{path}': missing service or negative docs pattern."
        if any(val.index(item) > val.index(negative) for item in included):
            return False, f"At '{path}': negative pattern must follow positive patterns."
        sample_excluded_path = str(rule.get("exclude", "docs/**")).replace("**", "readme.md").replace("*", "readme")
        if any(isinstance(pattern, str) and not pattern.startswith("!") and fnmatch.fnmatch(sample_excluded_path, pattern)
               for pattern in val[val.index(negative) + 1:]):
            return False, f"At '{path}': a later positive pattern re-includes excluded files."

    if "same_step" in assertion:
        rule = assertion["same_step"]
        if not isinstance(val, list):
            return False, f"At '{path}': expected a list of steps."
        matched = any(
            isinstance(step, dict)
            and str(rule.get("run_contains", "")).lower() in str(step.get("run", "")).lower()
            and str(rule.get("if_contains", "")).lower() in str(step.get("if", "")).lower()
            for step in val
        )
        if not matched:
            return False, f"At '{path}': run and condition must belong to the same step."

    if "step_order" in assertion:
        rule = assertion["step_order"]
        if not isinstance(val, list):
            return False, f"At '{path}': expected a list of steps."
        first = str(rule.get("before", "")).lower()
        second = str(rule.get("after", "")).lower()
        positions = [
            next((index for index, step in enumerate(val)
                  if isinstance(step, dict) and needle in str(step.get("uses", "")).lower()), None)
            for needle in (first, second)
        ]
        if not first or not second or None in positions or positions[0] >= positions[1]:
            return False, f"At '{path}': {first} must appear before {second}."

    if "step_run_order" in assertion:
        rule = assertion["step_run_order"]
        if not isinstance(val, list):
            return False, f"At '{path}': expected a list of steps."
        first = str(rule.get("before", "")).lower()
        second = str(rule.get("after", "")).lower()
        positions = [
            next((index for index, step in enumerate(val)
                  if isinstance(step, dict) and needle in str(step.get("run", "")).lower()), None)
            for needle in (first, second)
        ]
        if not first or not second or None in positions or positions[0] >= positions[1]:
            return False, f"At '{path}': a step running {first} must appear before a step running {second}."

    if "text_order" in assertion:
        rule = assertion["text_order"]
        first = str(rule.get("before", ""))
        second = str(rule.get("after", ""))
        if not isinstance(val, str) or not first or not second or first not in val or second not in val or val.index(first) >= val.index(second):
            return False, f"At '{path}': {first} must appear before {second}."

    if "forbid_text_recursive" in assertion:
        pattern = re.compile(assertion["forbid_text_recursive"], re.IGNORECASE)
        def contains_forbidden(item: Any) -> bool:
            if isinstance(item, dict):
                return any(pattern.search(str(key)) or contains_forbidden(value) for key, value in item.items())
            if isinstance(item, list):
                return any(contains_forbidden(value) for value in item)
            return bool(pattern.search(str(item)))
        if contains_forbidden(val):
            return False, f"At '{path}': forbidden text remains."

    if "forbid_run_text" in assertion:
        pattern = re.compile(assertion["forbid_run_text"], re.IGNORECASE)
        if not isinstance(val, list):
            return False, f"At '{path}': expected a list of steps."
        if any(isinstance(step, dict) and pattern.search(str(step.get("run", ""))) for step in val):
            return False, f"At '{path}': a run step contains forbidden inline text."

    if "step_using_with" in assertion:
        rule = assertion["step_using_with"]
        if not isinstance(val, list) or not any(
            isinstance(step, dict)
            and rule.get("uses", "").lower() in str(step.get("uses", "")).lower()
            and isinstance(step.get("with"), dict)
            and bool(step["with"].get(rule.get("with_key", "")))
            and ("with_value_contains" not in rule or
                 str(rule["with_value_contains"]) in str(step["with"].get(rule.get("with_key", ""), "")))
            for step in val
        ):
            return False, f"At '{path}': required action with {rule.get('with_key')} was not found."

    # 4. Not contains check
    if "not_contains" in assertion:
        forbidden_items = assertion["not_contains"]
        if not isinstance(forbidden_items, list):
            forbidden_items = [forbidden_items]

        for item in forbidden_items:
            if isinstance(val, (list, dict, str)) and item in val:
                return False, f"At '{path}': found forbidden item {item!r}."

    # 5. Steps list checking: has_step_using
    if "has_step_using" in assertion:
        target_action = assertion["has_step_using"].lower()
        if not isinstance(val, list):
            return False, f"At '{path}': expected a list of steps, got {type(val).__name__}."

        found = False
        for step in val:
            if isinstance(step, dict) and "uses" in step:
                uses_val = str(step["uses"]).lower()
                if target_action in uses_val:
                    found = True
                    break
        if not found:
            return False, f"Steps list at '{path}' is missing a step using '{assertion['has_step_using']}'."

    # 6. Steps list checking: has_step_with_run
    if "has_step_run_regex" in assertion:
        pattern = assertion["has_step_run_regex"]
        if not isinstance(val, list) or not any(
            isinstance(step, dict) and isinstance(step.get("run"), str)
            and re.search(pattern, step["run"])
            for step in val
        ):
            return False, f"Steps list at '{path}' has no run step matching {pattern!r}."

    if "has_step_with_run" in assertion:
        target_run = assertion["has_step_with_run"].lower()
        if not isinstance(val, list):
            return False, f"At '{path}': expected a list of steps, got {type(val).__name__}."

        found = False
        for step in val:
            if isinstance(step, dict) and "run" in step:
                run_val = str(step["run"]).lower()
                if target_run in run_val:
                    found = True
                    break
        if not found:
            return False, f"Steps list at '{path}' is missing a step running '{assertion['has_step_with_run']}'."

    # 7. Steps list checking: has_step_with_if
    if "has_step_with_if" in assertion:
        target_if = assertion["has_step_with_if"].lower()
        if not isinstance(val, list):
            return False, f"At '{path}': expected a list of steps, got {type(val).__name__}."

        found = False
        for step in val:
            if isinstance(step, dict) and "if" in step:
                if_val = str(step["if"]).lower()
                if target_if in if_val:
                    found = True
                    break
        if not found:
            return False, f"Steps list at '{path}' is missing a step with conditional if containing '{assertion['has_step_with_if']}'."

    return True, "Assertion passed."


def validate_scenario_assertions(
    content_or_path: Union[str, Path],
    assertions: List[Dict[str, Any]],
) -> ValidationResult:
    """Validate a workflow against a list of semantic assertions."""
    data, err = _load_yaml(content_or_path)
    if err or data is None or not isinstance(data, dict):
        return ValidationResult(
            success=False,
            message="Cannot evaluate assertions: invalid YAML syntax",
            errors=[err or "Parsed YAML is not a dictionary"],
        )

    for assertion in assertions:
        passed, fail_msg = check_yaml_assertion(data, assertion)
        if not passed:
            custom_msg = assertion.get("message")
            display_msg = f"{custom_msg} ({fail_msg})" if custom_msg else fail_msg
            return ValidationResult(
                success=False,
                message=display_msg,
                errors=[display_msg],
            )

    return ValidationResult(
        success=True,
        message="All scenario requirements verified successfully",
    )


def validate_from_spec(
    validation_spec: Dict[str, Any],
    context: Optional[Dict[str, Any]] = None,
) -> ValidationResult:
    """Validate learner solution according to a challenge validation specification.

    Supports:
    - type: "workflow" / "yaml" / "action": Validates workflow, generic YAML, or action metadata.
    - type: "command": Runs command and tests output.
    - type: "file_exists": Verifies a required file was created.
    """
    v_type = validation_spec.get("type", "command")
    cwd = context.get("workspace_path") if context else None

    if v_type in ("workflow", "yaml", "action"):
        file_path = validation_spec.get("file")
        if file_path and cwd:
            target = (Path(cwd) / file_path).resolve()
            if not target.is_relative_to(Path(cwd).resolve()):
                return ValidationResult(False, "Exercise path escapes its workspace")
        elif file_path:
            target = Path(file_path)
        else:
            target = validation_spec.get("content", "")

        # Generic YAML and action metadata do not use the workflow schema.
        if v_type in ("yaml", "action"):
            data, error = _load_yaml(target)
            if error or not isinstance(data, dict):
                message = error or "YAML document must be a mapping"
                return ValidationResult(False, f"Invalid YAML: {message}", errors=[message])
            if v_type == "action":
                runs = data.get("runs")
                runtime = runs.get("using") if isinstance(runs, dict) else None
                if not isinstance(runtime, str) or runtime not in {"composite", "node20", "node24", "docker"}:
                    return ValidationResult(False, "Action metadata needs a supported runs.using value")
                if runtime == "composite":
                    steps = runs.get("steps")
                    if not isinstance(steps, list) or not steps:
                        return ValidationResult(False, "Composite action needs steps")
                    if any(isinstance(step, dict) and step.get("run") and not step.get("shell") for step in steps):
                        return ValidationResult(False, "Composite run steps need an explicit shell")
                if runtime in {"node20", "node24"} and not runs.get("main"):
                    return ValidationResult(False, "JavaScript action needs runs.main")
                if runtime == "docker" and not runs.get("image"):
                    return ValidationResult(False, "Docker action needs runs.image")
                base_res = ValidationResult(True, "Local action metadata syntax and runtime checked")
            else:
                base_res = ValidationResult(True, "YAML syntax is valid")
        else:
            base_res = validate_workflow(target, workspace_path=Path(cwd) if cwd else None)
        if not base_res.success:
            return base_res

        # Layer 2: Negative check (did learner actually modify the file from starter?)
        starter = context.get("starter_manifest") if context else None
        if starter and isinstance(target, Path) and target.is_file():
            current_content = target.read_text(encoding="utf-8").strip()
            if current_content == starter.strip() and not validation_spec.get("file_assertions"):
                return ValidationResult(
                    success=False,
                    message=f"{'Workflow' if v_type == 'workflow' else 'YAML file'} has not been modified. Use [e] to edit and fix it.",
                    errors=["File matches starter manifest without changes"],
                )

        # Layer 3: Semantic Assertions
        assertions = validation_spec.get("assertions")
        if assertions:
            assert_res = validate_scenario_assertions(target, assertions)
            if not assert_res.success:
                return assert_res

        for file_check in validation_spec.get("file_assertions", []):
            rel = Path(file_check.get("file", ""))
            if not cwd or not str(rel) or rel.is_absolute():
                return ValidationResult(False, "Invalid supporting file path")
            source = (Path(cwd) / rel).resolve()
            if not source.is_relative_to(Path(cwd).resolve()) or not source.is_file():
                return ValidationResult(False, f"Supporting file {rel} is missing or outside the workspace")
            source_text = source.read_text(encoding="utf-8")
            for required in file_check.get("contains", []):
                if required not in source_text:
                    return ValidationResult(False, f"Supporting file {rel} must contain {required!r}")
            for forbidden in file_check.get("not_contains", []):
                if forbidden in source_text:
                    return ValidationResult(False, f"Supporting file {rel} still contains {forbidden!r}")

        if assertions:
            base_res.message += f"; {len(assertions)} scenario assertion(s) passed"
        if v_type == "yaml":
            base_res.message += "; generic YAML mapping checked; no GitHub workflow was run"
        elif v_type == "action":
            base_res.message += "; supporting file assertions checked; no GitHub action was run"
        return base_res

    if v_type == "file_exists":
        file_path = validation_spec.get("file", "")
        target = Path(cwd) / file_path if cwd else Path(file_path)
        if target.exists():
            return ValidationResult(success=True, message=f"File {file_path} exists.")
        return ValidationResult(
            success=False,
            message=f"File {file_path} does not exist.",
            errors=[f"Missing file: {file_path}"],
        )

    # Default to command execution
    command = validation_spec.get("command", "")
    return validate_command_output(
        command=command,
        expected_contains=validation_spec.get("expected_contains"),
        expected_not_contains=validation_spec.get("expected_not_contains"),
        timeout=validation_spec.get("timeout", 10),
        cwd=cwd,
    )
