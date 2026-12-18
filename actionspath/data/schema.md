# ActionsPath course content schema

Chapter files live in `actionspath/data/chapters/` as `NN-slug.yaml`. The optional prerequisite is Chapter 0; the core course is Chapters 1–30. Boss labs live in `actionspath/data/labs/` as `lab-NN.yaml`. Run `python -m actionspath.content.quality` after editing content.

Legacy chapters without `schema_version` load as version 1. Chapters using the pilot `predict_execution` or `log_diagnosis` types declare `schema_version: 2`. Unknown versions fail loading instead of being interpreted as an older format. Existing progress IDs remain stable.

## Chapter flow

Each chapter follows **concepts → command practice → scenarios → quiz**. A module boss lab follows its chapters. Use short explanations, a concrete example, a task that changes or inspects something observable, feedback, and later recall. A learner may skip work, but skipped work does not count as mastery.

Each module also has an optional `data/recall/recall-NN.yaml` build-from-memory exercise. This is separate from the chapter and Boss Lab sequence. It contains a `recall` mapping with `title`, `task`, `workflow` (a relative path under the isolated recall workspace), `explanation_prompt`, `rubric` (short ideas to self-check), `hints` (ordered and optional to reveal), and `objectives` using the Boss Lab assertion format. Give the learner an empty file, ask for a short design explanation, and check the workflow with the same local validator as a Boss Lab. Keep objectives focused: a validator pass checks local structure, while the learner self-checks the explanation. Neither result advances chapter navigation or awards points. Record missed objective IDs and rubric item IDs for scheduled review; do not store the authored workflow or prose in progress JSON.

```yaml
chapter:
  number: 1
  title: Workflow Anatomy
  description: Learn triggers, jobs, runners, and steps.
  duration_minutes: 25
  difficulty: beginner            # beginner | intermediate | advanced
  priority: essential             # essential | important | optional
  objectives:                     # Learning goals shown at chapter start
    - Explain what starts a workflow.
  prerequisites:                  # Recommended chapters before this one
    - "Chapter 0: Before Your First Workflow"

concepts:
  - title: What starts a workflow?
    priority: essential           # essential | important | optional
    content: |
      The top-level `on` key declares events that may start a workflow.
      For example, `on: [push]` responds to pushes on GitHub.
    key_points:
      - A local Git commit alone does not trigger GitHub Actions.

command_practice:
  - id: inspect-workflow
    title: Inspect the workflow file
    instructions: Run a command to see the starter workflow in the local practice repository.
    command_hint: cat .github/workflows/ci.yml
    validation:
      type: command_output
      command: cat .github/workflows/ci.yml
      expected_contains: "jobs:"
    points: 10

scenarios:
  - id: add-push-trigger
    title: Add a push trigger
    description: Edit `.github/workflows/ci.yml` so the workflow runs on push.
    manifest: |
      name: CI
      jobs:
        test:
          runs-on: ubuntu-latest
          steps:
            - run: echo test
    hints:
      - Look near the top level of the YAML document.
      - Add `on: push` next to `name` and `jobs`.
    solution_validation:
      type: workflow
      file: .github/workflows/ci.yml
      assertions:
        - path: "on"
          contains: push
          message: Add a push event trigger.
    points: 25

quiz:
  passing_score: 70
  questions:
    - id: trigger-key
      type: fill_yaml
      question: Which top-level key declares workflow events?
      yaml_template: |
        ___: push
      expected: "on"
      explanation: "The `on` key selects the events that may start the workflow."
      points: 10
```

## Supported fields

- `chapter`: `number` and `title` are required. `description`, `duration_minutes`, `difficulty` (`beginner` | `intermediate` | `advanced`), `priority` (`essential` | `important` | `optional`), `objectives`, and `prerequisites` are optional metadata.
- `concepts`: a nonempty list of `title` and Markdown `content`; optional `priority`, `key_points`, and structured `diagram` data.
- `command_practice`: optional list. Each item needs a unique `id`, `title`, `instructions`, `command_hint`, `validation`, and `points`. The hint is shown only when the learner asks for it.
- `scenarios`: optional list. Each item needs a unique `id`, `title`, `description`, `manifest`, `solution_validation`, and `points`. `hints` and supporting `files` are optional.
- Scenario `tools` is an optional list of suggested editor, diff, or inspection methods shown before work. A `debrief` mapping with nonempty `cause` and `fix` is shown only after successful validation. Without it, the first description line and final hint provide a short fallback. Prefer authored debriefs when those lines are not enough. The `[e]` action opens the editor for scenario files.
- `quiz.questions`: optional list. Give each question a unique stable `id`, `type`, `question`, `explanation`, and `points`. The supported types are `multiple_choice`, `true_false`, `fill_yaml`, `command_challenge`, `predict_execution`, and `log_diagnosis`. Correct values for `fill_yaml` are case sensitive.

The two pilot types remain inside the quiz stage. `predict_execution` supplies a small `jobs` mapping with only `needs`, a `failed_jobs` list, and a `target_status` (`success`, `failed`, or `skipped`). Learners enter comma-separated job IDs; the checker computes final statuses from the unconditional dependency graph and accepts any ID order. Unsupported `if`, matrix, event and runner behavior must not appear in the fixture. `log_diagnosis` supplies a synthetic `log`, separate `cause_options` and `fix_options`, and letter keys `correct_cause` and `correct_fix`. Learners answer with two letters such as `B,C`. Give plausible distractors and a repair that directly addresses the logged failure. Both types need a hint and a worked explanation; incorrect answers get a targeted clue without revealing the answer immediately. Set `required_for_mastery: true` when a pilot task must be passed even if the overall quiz score is high; such a question cannot be displaced by the error bank. Existing completed chapter records remain intact.

A practice `validation` can set `command` to identify the command family, `command_regex` to constrain syntax, `expected_contains` for observable text, and `output_regex` for variable output such as a hash. A successful exit alone is not enough when the task calls for a specific action. For an empty-output command, seed a fixture or add a command-specific check. Do not use an empty `expected_contains` as the only assertion.

A scenario `solution_validation` uses `type: workflow` for GitHub Actions workflows, `type: action` for `action.yml` metadata, or `type: yaml` for generic YAML. All require a relative `file` path inside the workspace. Workflow validation checks YAML, GitHub Actions structure, job dependencies, and `actionlint` when available. Action metadata validation checks its runtime and required fields. Generic YAML validation checks syntax and mapping structure. All types then check their assertions. A `file_assertions` list can check required or forbidden text in supporting files such as JavaScript source. The starter must fail; a known-good repair must pass through the scenario engine.

Assertions use a dot-separated `path` into the parsed YAML, with numeric indices for lists. Supported checks include `exists`, `absent`, `equals`, `contains`, `not_contains`, `matches_regex`, `has_step_using`, `has_step_with_run`, `has_step_run_regex`, `has_step_with_if`, `same_step`, `step_using_with`, `paths_include_exclude`, `forbid_text_recursive`, and `forbid_run_text`. `has_step_run_regex` matches the body of at least one `run` step and helps distinguish an executed command from text that merely mentions it. Prefer checks that express the task's outcome and accept equivalent valid solutions. Check related conditions on the same step when their relationship matters.

## Boss labs

A boss lab has one `lab` mapping containing `module`, `id`, `title`, `badge`, `briefing`, `initial_files`, and `objectives`. Each objective has an `id`, `title`, `file`, `assertions`, and an optional `hint`. An optional `reflection` mapping supplies model explanations for `why`, `failure`, and `alternative` after a successful lab. Workflow files must pass full workflow validation before objective checks. Composite action metadata is validated as action metadata. A badge is awarded only when every objective passes.

## Author checklist

1. Verify the theory, example, task, expected repair, and grading rule say the same thing.
2. Check one valid repair and at least one plausible wrong repair using the same engine the learner uses.
3. Check command practice inside its seeded workspace; an unrelated successful command must fail.
4. Give every quiz question an explanation and a stable ID. Include delayed review for likely misconceptions.
5. Run `python -m actionspath.content.quality` and the test suite.
6. Say clearly when a local static check has not run a workflow on GitHub.
7. On the first use of an unfamiliar name or syntax, identify what each part names, where it comes from, and what it does. For example, distinguish the `actions/checkout` action repository from the project repository it checks out; do not treat owner or repository names as reserved YAML words.
8. Reinforce a likely mix-up with one decision or prediction task and feedback that explains the distinction.

## Optional chapter Recall card

A chapter may add `recall` near its metadata. `takeaways`, `commands`, and `traps` are lists of non-empty strings; include as many as the chapter needs. `questions` is a list of stable-ID quiz questions with a prompt, deterministic answer rule, and explanation. Supported types are `multiple_choice`, `true_false`, `fill_yaml`, `command_challenge`, `predict_execution`, and `log_diagnosis`. IDs must be unique within the chapter. If `recall.questions` is absent, chapter quiz questions provide a temporary fallback. Chapter Recall uses the `chapter_recall` progress key, separate from module build-from-memory `recall`.
