"""Exercise the same grading routes used by learners."""

from pathlib import Path
import pytest

from actionspath.cicd.labs import load_boss_lab, validate_boss_lab
from actionspath.cicd.validator import ValidationResult, check_yaml_assertion, validate_practice_attempt
from actionspath.cicd.workspace import WorkspaceManager
from actionspath.content.loader import get_available_chapters, load_chapter
from actionspath.scenarios.engine import ScenarioEngine
from actionspath.quiz.engine import QuizEngine
from actionspath.utils import progress


def test_chapter_zero_yaml_scenario_runner(tmp_path):
    scenario = load_chapter(0)["scenarios"][0]
    assert scenario["id"] == "fix-yaml-syntax"
    engine = ScenarioEngine(workspace_manager=WorkspaceManager(tmp_path))
    assert engine.start_scenario({**scenario, "_chapter_num": 0}).success
    target = engine.current_context.workflow_path
    assert target.relative_to(tmp_path).as_posix().endswith("config/settings.yml")
    assert not engine.validate_solution().success
    target.write_text("name: System Configuration\nsettings:\n  enabled: true\n  timeout: 60\nnotifications:\n  - email\n  - slack\n")
    assert not engine.validate_solution().success
    target.write_text("name: System Configuration\nsettings:\n  enabled: true\n  timeout: 30\nnotifications:\n  - email\n  - slack\n")
    assert engine.validate_solution().success


def test_every_scenario_starter_requires_a_repair(tmp_path):
    manager = WorkspaceManager(tmp_path)
    for chapter in get_available_chapters():
        for scenario in load_chapter(chapter).get("scenarios", []):
            engine = ScenarioEngine(workspace_manager=manager)
            label = f"chapter {chapter}: {scenario['id']}"
            assert engine.start_scenario({**scenario, "_chapter_num": chapter}).success, label
            assert not engine.validate_solution().success, label
            target = engine.current_context.workflow_path
            target.write_text(target.read_text() + "\n# unrelated comment\n")
            assert not engine.validate_solution().success, f"{label} accepts an unrelated comment"


@pytest.mark.parametrize("chapter,scenario_id,old,new,wrong,supporting", [
    (22, "fix-missing-composite-shell", 'run: echo "Initializing environment..."', 'run: echo "Initializing environment..."\n      shell: bash', 'run: echo "Initializing environment..."\n      shell: sh', False),
    (22, "invoke-local-composite-action", 'run: ./scripts/setup-env.sh', 'uses: ./.github/actions/setup-env', 'uses: ./.github/actions/other', False),
    (23, "fix-deprecated-node-runtime", "using: 'node16'", "using: 'node24'", "using: 'node20'", False),
    (23, "add-core-set-failed-handling", 'console.error(error.message);', 'core.setFailed(error.message);', 'console.log(error.message);', True),
    (24, "fix-docker-action-metadata", "    required: true", "    required: true\nruns:\n  using: docker\n  image: Dockerfile", "    required: true\nruns:\n  using: docker\n  image: docker://alpine:3.19", False),
    (24, "switch-to-prebuilt-docker-image", "image: 'Dockerfile'", "image: 'docker://ghcr.io/acme-corp/analyzer:v1.0'", "image: 'docker://ghcr.io/acme-corp/analyzer:latest'", False),
])
def test_action_metadata_scenarios_use_the_real_runner(tmp_path, chapter, scenario_id, old, new, wrong, supporting):
    scenario = next(s for s in load_chapter(chapter)["scenarios"] if s["id"] == scenario_id)
    engine = ScenarioEngine(workspace_manager=WorkspaceManager(tmp_path))
    assert engine.start_scenario({**scenario, "_chapter_num": chapter}).success
    assert not engine.validate_solution().success
    target = (engine.current_context.workspace_path / ".github/actions/metric-collector/dist/index.js"
              if supporting else engine.current_context.workflow_path)
    text = target.read_text()
    assert old in text
    target.write_text(text.replace(old, wrong))
    assert not engine.validate_solution().success
    target.write_text(text.replace(old, new))
    result = engine.validate_solution()
    assert result.success, (chapter, scenario_id, result.message)


@pytest.mark.parametrize("chapter,scenario_id,repair,wrong", [
    (19, "fix-codeql-step-sequence",
     lambda text: text.replace("      - uses: github/codeql-action/analyze@v3\n      - uses: github/codeql-action/init@v3\n        with:\n          languages: python",
                               "      - uses: github/codeql-action/init@v3\n        with:\n          languages: python\n      - uses: github/codeql-action/analyze@v3"),
     lambda text: text.replace("github/codeql-action/init@v3", "github/codeql-action/init@v4")),
    (20, "pin-action-to-sha",
     lambda text: text.replace("actions/checkout@v4", "actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11"),
     lambda text: text.replace("actions/checkout@v4", "actions/checkout@v4.1.1")),
    (20, "pin-action-to-sha",
     lambda text: text.replace("actions/checkout@v4", "actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11"),
     lambda text: text.replace("actions/checkout@v4", "actions/checkout@" + "0" * 40)),
    (30, "configure-workflow-dispatch-runbook",
     lambda text: text.replace("inputs: {}", "inputs:\n      target_version:\n        description: Version tag to restore\n        required: true\n        type: string"),
     lambda text: text.replace("inputs: {}", "inputs:\n      target_version:\n        description: Version tag to restore\n        required: false\n        type: string")),
])
def test_scenario_repairs_reject_plausible_wrong_edits(tmp_path, chapter, scenario_id, repair, wrong):
    scenario = next(s for s in load_chapter(chapter)["scenarios"] if s["id"] == scenario_id)
    engine = ScenarioEngine(workspace_manager=WorkspaceManager(tmp_path))
    assert engine.start_scenario({**scenario, "_chapter_num": chapter}).success
    target = engine.current_context.workflow_path
    starter = target.read_text()
    target.write_text(wrong(starter))
    assert not engine.validate_solution().success
    target.write_text(repair(starter))
    result = engine.validate_solution()
    assert result.success, (chapter, scenario_id, result.message)


@pytest.mark.parametrize("chapter,scenario_id,old,repair,wrong", [
    (4, "fix-nested-expressions", "${{ github.sha }}", "github.sha", "github.ref"),
    (11, "fix-artifact-name-mismatch", "name: frontend-bundle", "name: web-bundle", "name: other-bundle"),
    (16, "fix-inline-secret-injection", "- run: ./deploy.sh --token ${{ secrets.DEPLOY_TOKEN }}",
     "- env:\n          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}\n        run: ./deploy.sh",
     "- run: ./deploy.sh --token ${{ secrets.DEPLOY_TOKEN }} # unsafe"),
    (16, "mask-dynamic-api-token", 'echo "TEMP_KEY=$TEMP_KEY" >> "$GITHUB_ENV"',
     'echo "::add-mask::$TEMP_KEY"\n          echo "TEMP_KEY=$TEMP_KEY" >> "$GITHUB_ENV"',
     'echo "TEMP_KEY=$TEMP_KEY" >> "$GITHUB_ENV"\n          echo "::add-mask::$TEMP_KEY"'),
    (18, "migrate-to-keyless-role", "aws-access-key-id: ${{ secrets.AWS_KEY }}\n          aws-secret-access-key: ${{ secrets.AWS_SECRET }}",
     "role-to-assume: arn:aws:iam::123456789012:role/ProductionRole",
     "role-to-assume: arn:aws:iam::123456789012:role/OtherRole"),
    (27, "enforce-smoke-test-before-switch", "- run: ./switch-traffic-to-green.sh\n      - run: ./run-smoke-tests.sh",
     "- run: ./run-smoke-tests.sh\n      - run: ./switch-traffic-to-green.sh",
     "- run: ./switch-traffic-to-green.sh\n      - run: ./run-smoke-tests.sh # smoke later"),
    (27, "add-automated-rollback-on-failure", "- run: ./verify-production-health.sh",
     "- run: ./verify-production-health.sh\n      - if: failure()\n        run: ./switch-traffic.sh --active blue",
     "- run: ./verify-production-health.sh\n      - if: failure()\n        run: echo rollback complete"),
    (28, "insert-metric-evaluation-gate", "- run: ./set-weight.sh 100",
     "- run: ./check-error-rate.sh\n      - run: ./set-weight.sh 100",
     "- run: ./set-weight.sh 100\n      - run: ./check-error-rate.sh"),
    (28, "add-canary-zero-traffic-rollback", "- run: ./set-weight.sh 100",
     "- run: ./set-weight.sh 100\n      - if: failure()\n        run: ./set-weight.sh 0",
     "- run: ./set-weight.sh 100\n      - run: ./set-weight.sh 0"),
    (29, "record-step-timing", 'echo "Running intensive build..."',
     'echo "Running intensive build..."\n          ELAPSED=$(( SECONDS - START_TIME ))\n          echo "Task completed in ${ELAPSED}s"',
     'echo "Running intensive build..."\n          echo "Task completed in ${ELAPSED}s"'),
    (29, "alert-on-slow-pipeline-duration", "runs-on: ubuntu-latest",
     "runs-on: ubuntu-latest\n    timeout-minutes: 10",
     "runs-on: ubuntu-latest\n    timeout-minutes: 60"),
    (30, "enforce-production-governance", "runs-on: ubuntu-latest",
     "runs-on: ubuntu-latest\n    environment:\n      name: production\n    concurrency:\n      group: production-deploy\n      cancel-in-progress: false",
     "runs-on: ubuntu-latest\n    environment:\n      name: production\n    concurrency:\n      group: production-deploy\n      cancel-in-progress: true"),
])
def test_later_scenario_repairs_match_their_prompts(tmp_path, chapter, scenario_id, old, repair, wrong):
    scenario = next(s for s in load_chapter(chapter)["scenarios"] if s["id"] == scenario_id)
    engine = ScenarioEngine(workspace_manager=WorkspaceManager(tmp_path))
    assert engine.start_scenario({**scenario, "_chapter_num": chapter}).success
    target = engine.current_context.workflow_path
    starter = target.read_text()
    assert old in starter
    target.write_text(starter.replace(old, wrong))
    assert not engine.validate_solution().success, (chapter, scenario_id, "wrong repair passed")
    target.write_text(starter.replace(old, repair))
    result = engine.validate_solution()
    assert result.success, (chapter, scenario_id, result.message)


def test_scenario_resume_preserves_file_and_git_diff(tmp_path):
    scenario = load_chapter(1)["scenarios"][0]
    manager = WorkspaceManager(tmp_path)
    first = ScenarioEngine(workspace_manager=manager)
    assert first.start_scenario({**scenario, "_chapter_num": 1}).success
    target = first.current_context.workflow_path
    target.write_text(target.read_text() + "# learner edit\n")
    second = ScenarioEngine(workspace_manager=manager)
    assert second.start_scenario({**scenario, "_chapter_num": 1}).success
    assert "# learner edit" in second.current_context.workflow_path.read_text()
    assert "# learner edit" in second.get_diff()


def test_lab_three_rejects_conflicting_and_reincluded_filters(tmp_path):
    lab = load_boss_lab(3)
    template = """name: Monorepo Pipeline
on:
  push:
    paths:
      - 'api/**'
      - 'frontend/**'
      - '!docs/**'
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
jobs:
  build-services:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        service: [api, frontend]
    steps:
      - uses: actions/checkout@v4
      - run: echo build
      - uses: actions/upload-artifact@v4
        with:
          name: dist-${{ matrix.service }}
          path: dist/
  deploy:
    needs: build-services
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
"""
    target = tmp_path / ".github/workflows/ci.yml"
    target.parent.mkdir(parents=True)
    target.write_text(template)
    valid = validate_boss_lab(tmp_path, lab)
    assert valid.success, [x.message for x in valid.objectives if not x.passed]
    target.write_text(template.replace("      - '!docs/**'", "    paths-ignore: ['docs/**']"))
    assert not validate_boss_lab(tmp_path, lab).success
    target.write_text(template.replace("      - '!docs/**'", "      - '!docs/**'\n      - 'docs/**'"))
    assert not validate_boss_lab(tmp_path, lab).success


def test_labs_one_and_two_have_valid_repairs_and_reject_shortcuts(tmp_path):
    samples = {
        1: """name: Production CI
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: echo \"${{ format('Build {0}', github.sha) }}\"
  test:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm test
""",
        2: """name: Heavy Build & Test
on: [push]
jobs:
  slow-build:
    runs-on: ${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, macos-latest]
        node: [18, 20]
    steps:
      - uses: actions/checkout@v4
      - run: df -h .
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ matrix.node }}
      - uses: actions/cache@v4
        with:
          path: ~/.npm
          key: ${{ runner.os }}-node-${{ hashFiles('**/package-lock.json') }}
      - run: npm ci && npm test
""",
    }
    for number, solution in samples.items():
        lab = load_boss_lab(number)
        workspace = tmp_path / str(number)
        target = workspace / ".github/workflows/ci.yml"
        target.parent.mkdir(parents=True)
        target.write_text(solution)
        result = validate_boss_lab(workspace, lab)
        assert result.success, (number, [o.message for o in result.objectives if not o.passed])
    target = tmp_path / "2/.github/workflows/ci.yml"
    target.write_text(samples[2].replace("- run: df -h .", "- run: echo 'df -h .'"))
    assert not validate_boss_lab(tmp_path / "2", load_boss_lab(2)).success
    target.write_text(samples[2].replace("runs-on: ${{ matrix.os }}", "runs-on: ubuntu-latest"))
    assert not validate_boss_lab(tmp_path / "2", load_boss_lab(2)).success


def test_lab_six_rollback_condition_must_share_step():
    steps = [{"run": "echo rollback"}, {"if": "failure()", "run": "echo checkout"}]
    assertion = {"path": "steps", "same_step": {"run_contains": "rollback", "if_contains": "failure()"}}
    assert not check_yaml_assertion({"steps": steps}, assertion)[0]
    steps[0]["if"] = "failure()"
    assert check_yaml_assertion({"steps": steps}, assertion)[0]


def test_lab_four_rejects_moved_unsafe_content(tmp_path):
    lab = load_boss_lab(4)
    workflow = """name: Audit
on: [push]
permissions:
  id-token: write
  contents: read
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - env:
          PR_TITLE: ${{ github.event.pull_request.title }}
        run: echo \"$PR_TITLE\"
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/deploy
          aws-region: us-east-1
      - run: ./deploy-to-aws.sh
"""
    target = tmp_path / ".github/workflows/ci.yml"
    target.parent.mkdir(parents=True)
    target.write_text(workflow)
    assert validate_boss_lab(tmp_path, lab).success
    target.write_text(workflow.replace("./deploy-to-aws.sh", "echo ${{ secrets.AWS_ACCESS_KEY_ID }}"))
    assert not validate_boss_lab(tmp_path, lab).success
    target.write_text(workflow.replace('echo "$PR_TITLE"', 'echo "${{ github.event.pull_request.title }}"'))
    assert not validate_boss_lab(tmp_path, lab).success


def test_lab_five_rejects_echo_only_scan(tmp_path):
    lab = load_boss_lab(5)
    for relative, starter in lab.initial_files.items():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(starter)
    action = tmp_path / ".github/actions/security-scan/action.yml"
    action.write_text("""name: Security Scan Action
description: Run scanner
inputs:
  token:
    description: Access token
    required: true
outputs:
  report-url:
    description: Report URL
    value: ${{ steps.scan.outputs.url }}
runs:
  using: composite
  steps:
    - id: scan
      shell: bash
      env:
        SCAN_TOKEN: ${{ inputs.token }}
      run: |
        bash scan.sh
        echo "url=https://example.com/report" >> "$GITHUB_OUTPUT"
""")
    workflow = tmp_path / ".github/workflows/verify.yml"
    workflow.write_text("""name: Enterprise Verification
on: [push]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/security-scan
        with:
          token: ${{ github.token }}
""")
    assert validate_boss_lab(tmp_path, lab).success
    action.write_text(action.read_text().replace('bash scan.sh', 'echo scan'))
    assert not validate_boss_lab(tmp_path, lab).success
    action.write_text(action.read_text().replace('echo scan', 'bash scan.sh'))
    (tmp_path / "scan.sh").unlink()
    assert not validate_boss_lab(tmp_path, lab).success


def test_actionlint_availability_is_explicit(monkeypatch):
    from actionspath.cicd import validator

    workflow = "name: CI\non: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n"
    monkeypatch.setattr(validator, "check_actionlint_installed", lambda: False)
    without = validator.validate_workflow(workflow)
    assert without.success and "actionlint" not in without.message
    monkeypatch.setattr(validator, "check_actionlint_installed", lambda: True)
    monkeypatch.setattr(validator, "run_actionlint", lambda *args, **kwargs: ValidationResult(True, "lint okay"))
    with_lint = validator.validate_workflow(workflow)
    assert with_lint.success and "actionlint" in with_lint.message


def test_unrelated_successful_command_does_not_pass_weak_practices():
    for chapter in (0, 3, 10, 12, 14, 18, 20):
        practice = load_chapter(chapter)["command_practice"][0 if chapter != 0 else 1]
        if practice.get("kind") == "decision":
            from actionspath.cicd.validator import validate_practice_decision
            assert not validate_practice_decision("echo anything", practice["validation"])
        else:
            assert not validate_practice_attempt("echo anything", ValidationResult(True, "", "anything"), practice["validation"])


def test_legacy_completion_is_not_mastery(tmp_path, monkeypatch):
    file = tmp_path / "progress.json"
    file.write_text('{"chapters":{"1":{"section":"completed","quiz_completed":true}}}')
    monkeypatch.setattr(progress, "get_progress_file", lambda: file)
    monkeypatch.setattr(progress, "get_progress_dir", lambda: tmp_path)
    status = progress.get_chapter_learning_status(1)
    assert status["finished"] and not status["mastered"]
    for section in ("practice", "scenarios", "quiz"):
        progress.save_section_result(1, section, "passed")
    assert progress.get_chapter_learning_status(1)["mastered"]


def test_wrong_answer_is_due_later_not_erased_immediately(tmp_path, monkeypatch):
    file = tmp_path / "progress.json"
    monkeypatch.setattr(progress, "get_progress_file", lambda: file)
    monkeypatch.setattr(progress, "get_progress_dir", lambda: tmp_path)
    question = {"_question_key": "1:q1", "question": "Example?", "correct": "A"}
    progress.save_to_error_bank(1, question, "B")
    assert not progress.record_review_success("1:q1")
    data = progress.load_progress()
    data["error_bank"][0]["next_review"] = "2000-01-01"
    file.write_text(__import__("json").dumps(data))
    assert progress.record_review_success("1:q1")
    assert not progress.load_error_bank()
    assert progress.get_later_recall_count() == 1
    assert progress.load_progress()["review_history"][0]["source_chapter"] == 1


def test_quiz_resume_restores_question_identity_and_first_try_score(tmp_path, monkeypatch):
    file = tmp_path / "progress.json"
    monkeypatch.setattr(progress, "get_progress_file", lambda: file)
    monkeypatch.setattr(progress, "get_progress_dir", lambda: tmp_path)
    quiz = {"questions": [
        {"id": "one", "type": "fill_yaml", "question": "Key one?", "expected": "on", "points": 10},
        {"id": "two", "type": "fill_yaml", "question": "Key two?", "expected": "jobs", "points": 10},
    ]}
    first = QuizEngine(1, quiz)
    first.prepare_questions(error_bank_percent=0)
    assert not first.check_answer("wrong").correct
    first.record_wrong_answer("wrong")
    state = first.get_state_for_persistence()
    progress.save_quiz_state(1, state["current_index"], state["answers"], state["total_points"],
                             state["hints_used"], state["question_keys"], state["wrong_attempts"])
    resumed = QuizEngine(1, quiz)
    saved = progress.load_quiz_state(1)
    assert resumed.prepare_questions(question_keys=saved["question_keys"])
    resumed.restore_state(saved)
    assert [q["id"] for q in resumed.questions] == ["one", "two"]
    assert resumed.check_answer("on").points_earned == 0
    changed = QuizEngine(1, {"questions": quiz["questions"][1:]})
    assert not changed.prepare_questions(question_keys=saved["question_keys"])


def test_practice_attempts_hints_and_skips_survive_resume(tmp_path, monkeypatch):
    file = tmp_path / "progress.json"
    monkeypatch.setattr(progress, "get_progress_file", lambda: file)
    monkeypatch.setattr(progress, "get_progress_dir", lambda: tmp_path)
    progress.save_practice_state(1, 2, {0}, 10, {"0": 2}, {"0": 1}, {1})
    state = progress.load_practice_state(1)
    assert state["attempts"] == {"0": 2}
    assert state["hints"] == {"0": 1}
    assert state["skipped"] == [1]
    progress.clear_practice_state(1)
    assert progress.load_practice_state(1) is None
    assert progress.load_progress()["chapters"]["1"]["practice_history"]["attempts"] == {"0": 2}
