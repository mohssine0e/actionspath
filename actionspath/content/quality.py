"""Static checks for course authoring mistakes."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import re

import yaml

from actionspath.learning.dependencies import predict_job_statuses


ASSERTION_RULES = {
    "equals", "value", "contains", "not_contains", "exists", "absent",
    "matches_regex", "has_step_using", "has_step_with_run", "has_step_run_regex", "has_step_with_if",
    "paths_include_exclude", "same_step", "forbid_text_recursive", "step_using_with",
    "forbid_run_text", "step_order", "step_run_order", "text_order",
}


def safe_relative_file(value: Any) -> bool:
    if not isinstance(value, str) or not value or Path(value).is_absolute():
        return False
    return all(part not in ("", ".", "..") for part in Path(value).parts)


def check_assertions(file: Path, owner: str, assertions: Any) -> list[str]:
    if not isinstance(assertions, list) or not assertions:
        return [f"{file.name}:{owner}: no solution assertions"]
    issues = []
    for index, assertion in enumerate(assertions, 1):
        label = f"{file.name}:{owner}: assertion {index}"
        if not isinstance(assertion, dict) or not isinstance(assertion.get("path"), str):
            issues.append(f"{label} needs a path")
            continue
        rules = ASSERTION_RULES.intersection(assertion)
        if len(rules) != 1:
            issues.append(f"{label} needs exactly one supported rule")
            continue
        rule = next(iter(rules))
        if rule in {"matches_regex", "has_step_run_regex", "forbid_text_recursive", "forbid_run_text"}:
            try:
                re.compile(assertion[rule])
            except (re.error, TypeError):
                issues.append(f"{label} has an invalid regular expression")
        if rule in {"same_step", "step_using_with", "paths_include_exclude", "step_order", "step_run_order", "text_order"} and not isinstance(assertion[rule], dict):
            issues.append(f"{label} needs a mapping for {rule}")
    return issues


def check_course_content(chapters_dir: Path, labs_dir: Path) -> list[str]:
    """Return author-facing errors; empty means all files meet the content contract."""
    issues: list[str] = []
    for file in sorted(chapters_dir.glob("*.yaml")):
        try:
            data = yaml.safe_load(file.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            issues.append(f"{file.name}: invalid YAML: {error}")
            continue
        if not isinstance(data, dict) or not isinstance(data.get("chapter"), dict):
            issues.append(f"{file.name}: missing chapter metadata")
            continue
        version = data.get("schema_version", 1)
        if type(version) is not int or version not in (1, 2):
            issues.append(f"{file.name}: unsupported schema_version {version!r}")
            continue
        chapter = data.get("chapter", {}).get("number")
        if not isinstance(chapter, int) or not data["chapter"].get("title"):
            issues.append(f"{file.name}: chapter needs number and title")
        if not isinstance(data.get("concepts"), list) or not data["concepts"]:
            issues.append(f"{file.name}: concepts must be a nonempty list")
        if not data.get("chapter", {}).get("objectives"):
            issues.append(f"{file.name}: chapter needs objectives")
        if data.get("chapter", {}).get("priority") not in {"essential", "important", "optional"}:
            issues.append(f"{file.name}: chapter needs a valid priority")
        if data.get("chapter", {}).get("difficulty") not in {"beginner", "intermediate", "advanced"}:
            issues.append(f"{file.name}: chapter needs a valid difficulty")
        if not data.get("chapter_summary"):
            issues.append(f"{file.name}: chapter needs chapter_summary")
        recall = data.get("recall", {})
        if not recall.get("questions"):
            issues.append(f"{file.name}: chapter needs recall questions")
        if not recall.get("explain"):
            issues.append(f"{file.name}: chapter needs an explain prompt")
        seen: set[str] = set()
        for section in ("command_practice", "scenarios"):
            for item in data.get(section, []):
                identifier = item.get("id")
                if not isinstance(identifier, str) or not identifier or identifier in seen:
                    issues.append(f"{file.name}: missing or duplicate {section} id {identifier!r}")
                seen.add(identifier)
                if section == "command_practice":
                    if not item.get("hint"):
                        issues.append(f"{file.name}:{identifier}: practice needs a hint")
                    spec = item.get("validation", {})
                    if item.get("kind") == "decision":
                        options = spec.get("options", [])
                        if (spec.get("type") != "decision" or not isinstance(options, list)
                                or spec.get("correct") not in options):
                            issues.append(f"{file.name}:{identifier}: invalid practice decision")
                        continue
                    if not spec.get("command") and not spec.get("command_regex"):
                        issues.append(f"{file.name}:{identifier}: no command check")
                    if not spec.get("expected_contains") and not spec.get("output_regex") and not spec.get("command_regex"):
                        issues.append(f"{file.name}:{identifier}: no observable or command-specific check")
                else:
                    debrief = item.get("debrief", {})
                    if not isinstance(debrief, dict) or not debrief.get("cause") or not debrief.get("fix"):
                        issues.append(f"{file.name}:{identifier}: scenario needs debrief cause and fix")
                    spec = item.get("solution_validation", {})
                    if spec.get("type") not in ("workflow", "yaml", "action") or not safe_relative_file(spec.get("file")):
                        issues.append(f"{file.name}:{identifier}: invalid scenario validation file/type")
                    if not item.get("manifest"):
                        issues.append(f"{file.name}:{identifier}: missing starter manifest")
                    for relative in item.get("files", {}):
                        if not safe_relative_file(relative):
                            issues.append(f"{file.name}:{identifier}: unsafe supporting file path {relative!r}")
                    for file_check in spec.get("file_assertions", []):
                        if not safe_relative_file(file_check.get("file")):
                            issues.append(f"{file.name}:{identifier}: unsafe file assertion path")
                        if not file_check.get("contains") and not file_check.get("not_contains"):
                            issues.append(f"{file.name}:{identifier}: empty file assertion")
                    issues.extend(check_assertions(file, str(identifier), spec.get("assertions")))
                    try:
                        starter = yaml.safe_load(item.get("manifest", ""))
                    except yaml.YAMLError:
                        starter = None  # Broken YAML may be the exercise itself.
                    jobs = starter.get("jobs", {}) if isinstance(starter, dict) else None
                    if isinstance(jobs, dict) and jobs:
                        for assertion in spec.get("assertions", []):
                            parts = assertion.get("path", "").split(".")
                            if len(parts) > 1 and parts[0] == "jobs" and parts[1] not in jobs:
                                issues.append(
                                    f"{file.name}:{identifier}: assertion refers to missing starter job {parts[1]!r}"
                                )
        question_ids: set[str] = set()
        for question in data.get("quiz", {}).get("questions", []):
            identifier = question.get("id")
            if not isinstance(identifier, str) or not identifier or identifier in question_ids:
                issues.append(f"{file.name}: missing or duplicate quiz id {identifier!r}")
            question_ids.add(identifier)
            if not question.get("explanation"):
                issues.append(f"{file.name}:{identifier}: missing explanation")
            if not question.get("hint"):
                issues.append(f"{file.name}:{identifier}: missing hint")
            if not question.get("retry_hint"):
                issues.append(f"{file.name}:{identifier}: missing retry_hint")
            if "difficulty" in question and (not isinstance(question["difficulty"], str) or question["difficulty"] not in {"foundation", "application", "transfer"}):
                issues.append(f"{file.name}:{identifier}: unsupported difficulty")
            if "required_for_mastery" in question and not isinstance(question["required_for_mastery"], bool):
                issues.append(f"{file.name}:{identifier}: required_for_mastery must be boolean")
            kind = question.get("type")
            if kind in {"predict_execution", "log_diagnosis"} and version < 2:
                issues.append(f"{file.name}:{identifier}: pilot question needs schema_version 2")
            if kind == "multiple_choice" and question.get("correct") not in question.get("options", []):
                issues.append(f"{file.name}:{identifier}: answer not in options")
            if kind == "true_false" and not isinstance(question.get("correct"), bool):
                issues.append(f"{file.name}:{identifier}: true_false answer must be boolean")
            if kind == "fill_yaml" and not isinstance(question.get("expected"), str):
                issues.append(f"{file.name}:{identifier}: missing fill_yaml expected value")
            if kind == "predict_execution":
                try:
                    statuses = predict_job_statuses(question.get("jobs"), question.get("failed_jobs", []))
                    if question.get("target_status") not in {"success", "failed", "skipped"}:
                        issues.append(f"{file.name}:{identifier}: invalid prediction target status")
                    if not any(status == question.get("target_status") for status in statuses.values()):
                        issues.append(f"{file.name}:{identifier}: prediction has no matching job")
                except (ValueError, TypeError) as error:
                    issues.append(f"{file.name}:{identifier}: invalid prediction graph: {error}")
            if kind == "log_diagnosis":
                if not isinstance(question.get("log"), str) or not question["log"].strip():
                    issues.append(f"{file.name}:{identifier}: missing diagnostic log")
                for field, answer in (("cause_options", "correct_cause"), ("fix_options", "correct_fix")):
                    options = question.get(field)
                    if not isinstance(options, list) or len(options) < 2 or not all(isinstance(choice, str) and choice for choice in options):
                        issues.append(f"{file.name}:{identifier}: invalid {field}")
                    elif question.get(answer) not in [chr(65 + i) for i in range(len(options))]:
                        issues.append(f"{file.name}:{identifier}: {answer} is not an option")
                if "evidence_options" in question:
                    options = question["evidence_options"]
                    if not isinstance(options, list) or len(options) < 2 or not all(isinstance(choice, str) and choice for choice in options):
                        issues.append(f"{file.name}:{identifier}: invalid evidence_options")
                    elif question.get("correct_evidence") not in [chr(65 + i) for i in range(len(options))]:
                        issues.append(f"{file.name}:{identifier}: correct_evidence is not an option")
            if kind not in {"multiple_choice", "true_false", "fill_yaml", "command_challenge", "predict_execution", "log_diagnosis"}:
                issues.append(f"{file.name}:{identifier}: unsupported question type {kind!r}")
            transfer = question.get("review_transfer")
            if transfer is not None:
                if not isinstance(transfer, dict):
                    issues.append(f"{file.name}:{identifier}: review_transfer must be a mapping")
                else:
                    choices = transfer.get("choices")
                    correct = transfer.get("correct")
                    if not all(isinstance(transfer.get(key), str) and transfer[key].strip()
                               for key in ("workflow", "prompt", "hint", "explanation")):
                        issues.append(f"{file.name}:{identifier}: incomplete review transfer text")
                    if not isinstance(choices, list) or len(choices) < 2 or not all(isinstance(choice, str) and choice for choice in choices):
                        issues.append(f"{file.name}:{identifier}: review transfer needs choices")
                    elif type(correct) is not int or not 1 <= correct <= len(choices):
                        issues.append(f"{file.name}:{identifier}: review transfer correct choice is invalid")
                    if type(transfer.get("lab_module")) is not int or not 1 <= transfer["lab_module"] <= 6:
                        issues.append(f"{file.name}:{identifier}: review transfer lab module is invalid")
    for file in sorted(labs_dir.glob("*.yaml")):
        try:
            data = yaml.safe_load(file.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            issues.append(f"{file.name}: invalid YAML: {error}")
            continue
        lab = data.get("lab", {}) if isinstance(data, dict) else {}
        if not all(lab.get(key) for key in ("module", "id", "title", "badge", "briefing", "initial_files", "objectives")):
            issues.append(f"{file.name}: incomplete lab metadata")
        for rel_path in lab.get("initial_files", {}):
            if not safe_relative_file(rel_path):
                issues.append(f"{file.name}: unsafe initial file path {rel_path!r}")
        objective_ids: set[str] = set()
        for objective in lab.get("objectives", []):
            objective_id = objective.get("id")
            if not isinstance(objective_id, str) or not objective_id or objective_id in objective_ids:
                issues.append(f"{file.name}: missing or duplicate objective id {objective_id!r}")
            objective_ids.add(objective_id)
            if not safe_relative_file(objective.get("file")):
                issues.append(f"{file.name}:{objective.get('id')}: unsafe objective file path")
            issues.extend(check_assertions(file, str(objective.get("id")), objective.get("assertions")))
    return issues


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent / "data"
    problems = check_course_content(root / "chapters", root / "labs")
    for problem in problems:
        print(problem)
    raise SystemExit(1 if problems else 0)
