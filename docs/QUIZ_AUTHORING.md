# Quiz authoring for the Chapter 2/3 pilot

Chapters 2 and 3 use `schema_version: 2`. Their quizzes keep the existing `quiz.questions` list and progress IDs. Add questions in learning order: `foundation` checks vocabulary, `application` uses a small workflow or log, and `transfer` changes the situation or combines evidence. The level is shown in the question header; it is a teaching label, not an automatic measure of difficulty.

Each question needs a stable `id`, `question`, `points`, `hint` and explanation. Use `required_for_mastery: true` only when the learner must answer that question to demonstrate the chapter objective; a skipped required question prevents a pass. A wrong first attempt earns no points even if the learner later gets it right. Missed questions enter delayed review.

## Dependency prediction

```yaml
- type: predict_execution
  id: ch02-predict-example
  difficulty: transfer
  question: "If build fails, which jobs are skipped?"
  jobs:
    build: {}
    lint: {}
    package: {needs: [build, lint]}
  failed_jobs: [build]
  target_status: skipped
  evidence_tier: simulated
  hint: "Follow each needs edge from build."
  explanation: "package is skipped; lint is independent."
  points: 10
```

The learner enters job IDs separated by commas or spaces. Order does not matter; `none` means an empty set. The model supports only unconditional `needs` relationships and final `success`, `failed`, or `skipped` statuses. Do not add `if`, matrix, runner or event behavior to a prediction graph. Use a separate conceptual question for those cases and cite the relevant GitHub documentation.

## Synthetic log diagnosis

```yaml
- type: log_diagnosis
  id: ch03-diagnose-example
  difficulty: transfer
  question: "Find the root cause, strongest evidence and direct repair."
  log: |
    Checkout completed.
    Files: app/package.json
    npm ci: ENOENT opening ./package.json
  cause_options: ["Wrong working directory", "Checkout failed"]
  evidence_options: ["Checkout completed", "Package is under app but npm opened ./package.json"]
  fix_options: ["Skip npm ci", "Run npm ci from app"]
  correct_cause: A
  correct_evidence: B
  correct_fix: B
  evidence_tier: synthetic_log
  hint: "Compare the two package paths."
  explanation: "Run the install step from app; checkout already succeeded."
  points: 10
```

Without `evidence_options`, the answer is two letters: cause and repair. With evidence choices, it is three letters: cause, evidence and repair. The log is a fixture, so say that clearly in the question and explanation. Make distractors plausible consequences or tempting shortcuts, and test one plausible wrong answer for each new item.

## Compatibility and checks

Existing question IDs stay stable. New items get new IDs. If a saved quiz has a different number of questions after a content update, the CLI restarts that attempt with a message so the learner receives the new items. Quiz state, chapter progress and review entries remain separate.

Run `python -m actionspath.content.quality` and the Chapter 2/3 quiz-route tests after editing content. Check the rendered question at a narrow terminal width and try a wrong answer before treating a new difficulty label as validated by a learner.

Technical reference, checked 2026-11-29: [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), especially `jobs.<job_id>.needs` and job-level `if`.
