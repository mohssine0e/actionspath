# ActionsPath Content Improvement Plan

Status: analysis of the current `0.3.10` content. No content edits yet. This plan focuses on learning quality, feedback, coverage, and consistency across Chapters 0–30.

## Current inventory

- 31 chapters (optional Chapter 0 + 30 core chapters), 6 modules.
- 93 concepts (normally 3 per chapter).
- 38 practice items: 36 are `decision` items and only 2 are command items.
- 61 scenarios.
- 257 quiz questions: 187 multiple choice, 31 true/false, 31 fill-YAML, 4 `predict_execution`, 4 `log_diagnosis`, 0 `command_challenge`.
- 6 boss labs and 6 build-from-memory exercises.
- Recall cards authored only for Chapters 1–10.
- Authored scenario debriefs: 24/61 (37 missing).
- Almost no authored quiz hints/retry hints (214/257 lack hints; effectively all lack retry hints).
- Only Chapters 2 and 3 have `objectives` or `prerequisites`; no chapter has `chapter_summary`.

## Guiding principles

1. Every concept should be explainable and testable: one concrete workflow/YAML example, one common failure, and one way to verify.
2. Every wrong answer should teach something: a hint, retry clue, or targeted concept link before revealing the worked answer.
3. Practice should build the skill the quiz measures: decisions plus workflow/YAML editing or local commands.
4. Every scenario ends with a short cause/fix debrief.
5. Every chapter has objectives and a recap that recall/explain mode can reuse.
6. Later chapters should be as strong as Chapters 1–4, not visibly thinner.

## Phase 1 — Feedback and hints (highest impact)

### 1.1 Quiz retry hints for all questions
- Add `hint` and `retry_hint` to all 257 quiz questions.
- For multiple choice / true-false: point to the decision rule or distinguishing fact without naming the answer.
- For fill-YAML: describe the field shape and allowed values without giving the exact value.
- For transfer items: make the retry hint specific to the misconception, not generic.
- Strengthen the content quality lint so missing hints on new questions are reported.

Acceptance:
- 0 quiz questions missing a hint or retry hint.
- Static quality check enforces the rule.

### 1.2 Better fallback feedback in the quiz engine
- For multiple choice: explain why the chosen option is wrong using the option text.
- For true/false: state which condition or counterexample refutes the claim.
- For fill-YAML: identify the YAML field that owns the value.
- Offer a link to the related concept/key point before showing the worked explanation.

Acceptance:
- No wrong answer in any question type produces only “Incorrect.”
- Wrong answers never reveal the final answer before a retry/skip if retry hints exist.

### 1.3 Scenario debriefs
- Author `debrief.cause` and `debrief.fix` for the 37 missing scenarios, prioritizing Chapters 11–19, 21–28, 0, 29, 30.
- Remove fallback wording that presents a last hint as a resolution once authored debriefs exist.

Acceptance:
- 61/61 scenarios have authored cause/fix debriefs.

## Phase 2 — Chapter scaffolding

### 2.1 Objectives and prerequisites
- Add 2–3 `objectives` and `prerequisites` to every chapter (including Chapter 0).
- Objectives should map to quiz, practice, and scenario items.

### 2.2 Chapter summaries
- Add a 3–5 point `chapter_summary` to every chapter.
- Surface it:
  - after concepts completion,
  - in the recall reference card,
  - as the model answer for explain-from-memory.

### 2.3 Concept depth pass
- Add a concrete workflow/YAML snippet to the 9 concepts that lack a code block:
  - 0-1, 0-2, 3-1, 3-3, 17-2, 18-2, 24-3, 29-3, 30-3.
- Expand short concepts:
  - 2-1, 2-3, 3-3, 17-3, 25-2.
- Add a “common mistake” or “what fails” example to thin chapters.

Acceptance:
- Every concept has a code/YAML block and a failure or verification example.
- No concept below the minimum content threshold.

## Phase 3 — Practice upgrade

### 3.1 Hands-on workflow/YAML practice
- Add at least one non-decision practice per chapter (workflow editing, YAML snippet, or local command where relevant).
- Priority chapters: 5–10, 11–15, 16–25, 27–30.
- Keep decision items; they are useful for quick checks.

### 3.2 Practice hints and feedback
- Add `hint`/explanation content to practice items where missing.
- Ensure wrong practice answers explain the workflow impact, not just pass/fail.

Acceptance:
- Each chapter has at least one decision and one hands-on practice.
- Practice attempts give a useful next step.

## Phase 4 — Quiz variety and mastery

### 4.1 Add missing question types
- Add `command_challenge` questions for:
  - Chapter 0: git commands
  - Chapter 3: `actionlint`
  - Chapter 25: `act`
  - Other chapters where commands/tools are taught
- Add `predict_execution` to:
  - Chapter 7 (matrix/fail-fast outcomes)
  - Chapter 15 (concurrency behavior)
  - Chapter 21 (reusable outputs)
- Add `log_diagnosis` to:
  - Chapter 18 (OIDC trust/permission denial)
  - Chapter 19 (CodeQL upload permission)
  - Chapter 22 (composite shell error)
  - Chapter 23 (JS action error handling)
  - Chapter 24 (Docker action entrypoint failure)

### 4.2 Balance later chapters
- Raise Chapters 11–30 from 8 to ~10 questions where useful.
- Ensure each chapter has 2–4 transfer items marked `required_for_mastery`.
- Audit the existing 257 questions for clarity, ambiguity, and redundancy after adding hints.

Acceptance:
- Every chapter has at least 2 question types beyond plain MCQ/TF.
- Every chapter's transfer items are required for mastery.

## Phase 5 — Recall and explain content

### 5.1 Author recall cards for all chapters
- Priority: Chapters 11–20, then 0 and 21–30.
- 3 questions per chapter, varied across recall/apply/transfer.
- Write takeaways, commands, and traps from the chapter itself, not recycled quiz wording.
- Once authored, stop falling back to recycled quiz questions for those chapters.

### 5.2 Authored explain prompts
- Add 1–2 `recall.explain` prompts per chapter with a model answer/rubric.
- Use the chapter summary as the base reference.

Acceptance:
- Chapters 0 and 11–30 have authored recall cards and explain prompts.
- Recall/exam selection prioritizes authored cards.

## Phase 6 — Modules, labs, and topic coverage

### 6.1 Module review circuits
- Either populate `review_scenarios` in `modules.yaml` and expose an optional module review command, or remove the dead field.

### 6.2 Security and permissions deep-dive
- Add/prefer concepts and scenarios for:
  - least-privilege `permissions` and `GITHUB_TOKEN`
  - `workflow_dispatch` inputs and `schedule` events
  - `pull_request_target` / fork security with a worked example
  - GitHub event payloads (`github.event`, PR base/head SHA)
- Expand existing chapters 16–20 rather than creating new chapters unless sequencing requires it.

### 6.3 Advanced additions
- Artifact attestations / SLSA provenance / SBOM in Chapter 20.
- `GITHUB_STEP_SUMMARY`, annotations, and observability in Chapter 29.
- Cache edge cases (branch scope, restore keys, OS collisions) in Chapter 10.
- Matrix edge cases (include/exclude precedence, dynamic JSON, max-parallel) in Chapter 7.
- Reusable workflow limits and output contracts in Chapter 21.
- Failure handling (`timeout-minutes`, retries, rollback gates) in Chapters 27–30.

Acceptance:
- Each topic has at least one concept, one quiz item, and one exercise/scenario.

## Suggested order of execution

1. Quiz hints/retry hints + fallback feedback + quality lint.
2. Missing scenario debriefs.
3. Objectives, prerequisites, summaries, thin-concept expansion.
4. Hands-on practice per chapter.
5. Recall/explain content for Chapters 11–30 and 0.
6. Quiz type variety and later-chapter balance.
7. Module review + new topical coverage.

## Verification

- `uv run python -m actionspath.content.quality --strict` reports zero issues.
- Full test suite passes.
- Spot-check each chapter through concepts → practice → scenarios → quiz in a clean state.
- Confirm hints never reveal the exact answer before a retry/skip and debriefs explain both cause and fix.
