# ActionsPath Quality and Learning Improvement Plan

Status: in progress. This document tracks the fixes identified in the review of commit `9f1c8b2` on 2026-11-27. The existing [PLAN.md](PLAN.md) records the initial Kubepath adaptation; this plan covers correctness, learning quality, and the learner experience after that initial implementation.

## Goal and boundaries

Keep the familiar learning sequence: **theory → command practice → broken workflow scenarios → quiz → module boss lab**. Improve the checks and feedback inside that sequence so a green result means the learner completed a valid task. Learners may skip or revisit work, but the UI must distinguish that from demonstrated mastery.

The first release of these improvements remains local and usable without a GitHub account or AI key. Live GitHub execution can be an optional later exercise; local validation must clearly state what it did and did not prove.

## Current baseline

- 31 chapter files: optional Chapter 0 plus 30 core chapters; 94 concepts, 33 command practices, 61 scenarios, 126 quiz questions, and six boss labs.
- Review run: 479 tests passed, one failed because an installed `actionlint` changed which error appeared first. This is a test reliability issue, not evidence that the validator accepted the starter workflow.
- One Chapter 0 scenario cannot pass via its actual runner. Boss Lab 3 awards all objectives for a workflow that `actionlint` rejects. Quiz score thresholds do not control chapter completion.
- Seven practices have an empty `expected_contains`; 13 quiz questions lack explanations; 60 of 61 scenarios have only one semantic assertion. These are audit counts, not targets to optimize mechanically: each exercise still needs a meaningful check.

## Progress tracker

| Milestone | Priority | Outcome | Status |
| --- | --- | --- | --- |
| M0 | P0 | Repair Chapter 0 and invalid Boss Lab 3 requirements | [x] |
| M1 | P0 | Make completion and mastery honest | [x] |
| M2 | P1 | Preserve learner work and stable quiz sessions | [x] |
| M3 | P1 | Make practice, scenario, and lab grading trustworthy | [x] |
| M4 | P1 | Correct early course content and AI/help text | [x] |
| M5 | P2 | Add delayed review and better feedback | [x] |
| M6 | P2 | Align UI, documentation, and test coverage | [x] |

Update a milestone only when its acceptance criteria pass. Record implementation commits and any changed decisions in the log at the end of this file.

## M0 — Repair the two false results

### Chapter 0 YAML scenario

**Problem:** `fix-yaml-syntax` asks for a general YAML configuration repair, but `solution_validation` uses `type: workflow` without `file`. The runner passes an empty string to workflow validation. The current acceptance test calls assertions directly and misses the failure.

- [x] Add a distinct `yaml` validation path in `actionspath/cicd/validator.py`: parse a specified file, check that the document is a mapping, compare it with the starter when required, then evaluate assertions. Do not require GitHub Actions `on` and `jobs` for generic YAML.
- [x] Let the scenario engine place an exercise file at an explicit relative path, such as `config/settings.yml`, and expose that same path for editing, diffing, resetting, and validation. Reject paths escaping the workspace.
- [x] Update Chapter 0's starter, instructions, and validation spec to use that path. Keep the task about tabs and nested key alignment; show a useful syntax error before semantic assertion errors.
- [x] Replace the direct-assertion acceptance test with a test that starts the scenario, writes the intended repair, and calls the same `validate_solution()` route used by the CLI. Include the unmodified starter and a plausible wrong repair.

**Acceptance:** The intended repair passes in the CLI route; the starter and wrong repair fail for understandable reasons; no workflow-only requirements are applied to the generic YAML file.

### Boss Lab 3 path filters

**Problem:** The lab requires both `push.paths` and `push.paths-ignore`. GitHub does not allow both for the same event. A valid solution should instead use positive patterns followed by a negative `!docs/**` pattern inside `paths` when needed. See [GitHub's path-filter rules](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow).

- [x] Change the objective and hints to require a valid include/exclude pattern in `push.paths`; remove the `push.paths-ignore` objective.
- [x] Validate that the positive service patterns and negative docs pattern occur in an order that gives the stated behavior.
- [x] Run the full workflow validator as a lab prerequisite before awarding a badge. Add a native cross-field rule for `paths` plus `paths-ignore`, so the outcome does not depend on whether `actionlint` is installed; use `actionlint` for extra feedback when available.
- [x] Add one valid full lab solution and at least two negative cases: the forbidden filter combination and a pattern order that re-includes docs.

**Acceptance:** A valid workflow can earn the badge. The previously badge-winning invalid workflow fails locally with a message explaining the conflicting filters, with or without `actionlint` installed.

## M1 — Separate navigation from mastery

**Problem:** The quiz computes `passed` against a 70% threshold, yet always returns `completed`; `run_chapter()` then marks the chapter complete. Practice and scenarios can be skipped and still advance. The current progress display cannot tell a learner what they actually demonstrated.

- [x] Define progress states for each section: `not_started`, `in_progress`, `attempted`, `passed`, and `skipped` where applicable. Keep chapter navigation open even after a failed or skipped section.
- [x] Define a chapter as **visited/finished** once the learner reaches the end, and **mastered** only when required practice/scenario checks pass and the quiz reaches its stated threshold. Make boss lab completion a separate achievement.
- [x] Change quiz return values to include pass/fail and score, not only `completed`/`quit`. A failed quiz should show missed topics and offer a retake or return to the lesson. A skipped quiz should never count as passed.
- [x] Keep a record of first-try accuracy, retries, hints, and skips. Awarding points after a retry is a product choice, but do not label it first-try mastery.
- [x] Version the progress JSON format and migrate old progress without deleting scores or chapter history. Treat old `completed` records as historical completion with unknown mastery unless evidence of a passing result exists.
- [x] Update the menu, `stats`, chapter completion screen, and module display to show finished, mastered, and boss lab status distinctly. Do not imply a certification from navigation alone.

**Acceptance:** Skipping every task can reach the next chapter but cannot produce a mastered chapter or a passed quiz. Passing all required checks produces both completion and mastery. Existing progress loads after migration.

## M2 — Resume the actual work

### Scenarios and practice

- [x] Preserve a scenario workspace on quit and normal back navigation. Clean it only after success, an explicit reset, or an explicit discard. On resume, reopen the same file with its edits and diff intact.
- [x] Key workspace state by chapter and scenario ID. Check that the saved path is inside the expected workspace root before using it. Make interrupted sessions recoverable after a process crash.
- [x] Persist command-practice item status, current item, and earned points. On resume, return to the first unfinished item; do not award points twice. Preserve the practice fixture until completion or reset.
- [x] Change “previous progress is restored” to a precise message only after verifying that the file state was restored.

### Quiz sessions

- [x] Give every question a stable ID. Add IDs to the 101 existing questions that lack one, or create a stable chapter-scoped migration ID until content is updated.
- [x] Save the exact selected quiz question IDs and order, including error-bank replacements. Restore those before applying the saved index, answers, score, and hints.
- [x] If course content changed and a saved question ID no longer exists, explain the reset and retain historical results. Do not silently attach old points to different questions.

**Acceptance:** Edit a scenario, quit, restart, and see the exact edit. Complete one practice item, quit, and resume at the next. Quit a quiz containing a review question and resume with the same question order and score.

## M3 — Strengthen validation without forcing one exact solution

### Command practice

- [x] Remove “press Enter to auto-run the suggested solution.” Show a small first hint, then a stronger hint, and offer the full command only when the learner asks for it. Running a command must be an explicit learner action.
- [x] Replace empty `expected_contains` checks in Chapters 0, 3, 10, 12, 14, 18, and 20. For commands whose correct output can be empty, seed a fixture that creates observable output or check both the command's meaning and resulting state.
- [x] Treat `validation.command` as specification data only if the validator uses it. Remove or rename unused fields so content authors know what is actually graded.
- [x] Prefer task-specific checks that allow equivalent commands: for example, verify Git status against a deliberately changed file, a computed hash against the fixture file, or a newly created file's contents. Include wrong commands that happen to exit zero in tests.
- [x] Fix Chapter 0's exit-code exercise to inspect `$?` from the preceding command instead of printing a hard-coded zero.

### Scenarios and boss labs

- [x] Give each scenario a known-good repair and at least one plausible wrong repair in acceptance fixtures. Run them through the scenario engine, not only individual assertions.
- [x] Audit all 61 scenarios for one-assertion gaps. Add checks where the task promises more than the assertion proves; keep simple exercises focused.
- [x] Validate each boss lab's workflow files with the complete YAML, structure, dependency, and available `actionlint` checks before objectives can pass. Validate composite-action metadata separately from workflow YAML.
- [x] Add predicates that relate conditions on the **same step**. Boss Lab 6's rollback command and `if: failure()` must belong to one rollback step; a condition on checkout must not satisfy it.
- [x] Replace fixed-index security checks with checks across the relevant job, step, and environment scopes. Boss Lab 4 must not pass if a static AWS key is moved to another step. Check for an actual OIDC authentication step, not only permission keys.
- [x] For Boss Lab 5, verify the composite action has useful steps, required inputs, a produced output, and a caller that passes the required input. A placeholder `echo` and empty metadata must not earn the badge.
- [x] Use tests to check both intended behavior and easy ways to game the checker. Avoid exact string requirements where equivalent valid workflows exist.

**Acceptance:** The seven weak practices reject an unrelated successful command. Every scenario has a passing repair. Each boss lab has a valid passing solution and at least one realistic wrong solution that fails; invalid GitHub workflows cannot earn a badge.

## M4 — Correct foundational teaching and remove inherited guidance

- [x] Rewrite Chapter 0's PR/CI explanation: a PR event triggers a workflow only when configured; runners may be GitHub-hosted or self-hosted; `actions/checkout` normally checks out the PR merge ref; a failed check blocks merging only when required by branch protection or a ruleset. Use [events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) and [status checks](https://docs.github.com/en/pull-requests/reference/status-checks) as source references.
- [x] Clarify exit-code scope: a failing step normally stops that job's later default steps, while independent jobs and explicit status conditions can continue. See [GitHub job dependencies](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-jobs).
- [x] Correct YAML wording: two spaces is this course's style convention, not a YAML requirement; `name:Build and Test` is not the mapping intended by the example, though a YAML parser can accept it as a scalar. Teach syntax and intended structure separately.
- [x] Review the first four chapters for unsupported absolutes, outdated examples, and mismatches between explanation, exercise, validator, and answer. Repeat the review module by module.
- [x] Remove Kubernetes and `kubectl` from learner-facing practice hints, Gemini prompts, config instructions, and course-authoring documentation. Update `actionspath/data/schema.md` to describe actual ActionsPath fields and a complete working example.
- [x] Add explanations to the 13 quiz questions missing them. For a wrong answer, keep the answer hidden during retry, but give a targeted hint after repeated attempts; show the explanation after a correct answer or skip.

**Acceptance:** A text search of learner-facing paths finds no accidental Kubepath/Kubernetes guidance. Chapter 0's claims match its examples and current GitHub behavior. Every quiz question has a usable explanation.

## M5 — Make repetition useful for memory

- [x] Keep wrong answers in a review queue after a same-session correct retry. Record first wrong answer, attempt count, last seen date, and next review date. Clear a weak item only after a later correct recall, not merely an immediate retry.
- [x] Add a small “Review weak areas” entry on the main menu and in `stats`, separate from starting a new chapter. Mix due review items into quizzes only when due, preserving quiz identity and the passing-score denominator.
- [x] Pilot a short optional progression for Chapter 2's `needs` key: later recall, a compact broken-workflow diagnosis, then an invitation to Module 1's Boss Lab. The four-stage chapter order and IDs stay unchanged. Keep the path optional until tested with a learner.
- [x] Add an optional end-of-module reflection: explain why a fix works, what failure it prevents, and one alternative. This can be self-check with a model explanation; AI should remain optional.
- [x] Measure review quality through first-try accuracy and later recall rather than XP alone. Show the learner which topic needs another pass, with a direct link to the relevant concept or scenario.

**Acceptance:** A wrong answer followed by an immediate correct retry remains due for future review. A later correct recall can retire it. Review is available without advancing the chapter or requiring an AI key.

## M6 — Align UI, documentation, and verification

- [x] Make validation results state what was checked: local YAML parse, workflow structure, dependency graph, `actionlint` if present, scenario assertions, and whether any workflow was actually run. Do not call a static check a production deployment test.
- [x] Describe practice workspaces accurately: commands run locally with the user's permissions; changing the working directory is not a sandbox. Show a concise notice before the first command-practice session. Consider an optional stronger container sandbox only as a later feature.
- [x] Update `README.md` to distinguish multiple-choice, true/false, and fill-YAML quizzes, explain skip versus mastery, and describe what boss badges validate. Include `actionspath stats` and show lab completions there.
- [x] Make the `actionlint` tests deterministic by explicitly testing both installed and unavailable modes. Use a valid starter when testing “unmodified” feedback, or assert the intended class of failure rather than whichever check happens to run first.
- [x] Add content linting in CI for required fields, unique stable IDs, answer validity, explanation presence, file-path safety, and assertion schemas. Add a cross-field check for invalid GitHub trigger combinations.
- [x] Run isolated learner journeys for Chapter 0, Chapter 1, and each boss lab at 80/120 columns. Actual PTY routes covered hands-on practice, scenario hints and skips, quiz retry and chapter completion, six solved lab badges, and an editor launch; an earlier isolated CLI route checked saved quiz resume and lab diff/reset/verify. Mid-session resize remains a V2 reliability check.

**Acceptance:** The full test suite passes with and without `actionlint`. Docs match observed behavior. A learner can tell the difference between a local static pass and a workflow that was executed on GitHub.

## Suggested delivery order

1. **Correctness patch:** M0, then the test reliability part of M6. Do this before promoting Chapter 0 or Boss Lab 3.
2. **Honest progress:** M1 and M2. This prevents bad completion data and lost edits.
3. **Trustworthy exercises:** M3 and M4, starting with the first module and all six boss labs.
4. **Learning improvements:** M5, then the remaining UI and documentation work in M6.

For each merged milestone, run targeted tests, the full suite, and the relevant interactive learner journey. Stop adding checks once the stated behavior and a plausible wrong answer are covered; avoid tests that merely repeat implementation details.

## Decision and change log

| Date | Milestone | Decision or change | Commit / evidence |
| --- | --- | --- | --- |
| 2026-11-27 | Plan created | Preserve the Kubepath-style sequence while separating navigation from mastery. | Review of `9f1c8b2` |
| 2026-11-27 | M0–M6 implementation pass | Repaired Chapter 0 and Lab 3; separated mastery, preserved work, added delayed review, strengthened lab checks, content lint, docs, and reflection. Remaining unchecked criteria are still open. | Local test suite and UI smoke checks; see worktree diff |
| 2026-11-28 | Scenario audit and progress follow-up | Tested all 61 starters against an unrelated comment; fixed CodeQL step order, SHA pinning, and rollback input exercises. Added passing and wrong repairs for those three. Section entry now records work in progress and retries retain earlier results and mastery. Added repeat-attempt clues to Chapters 0–3. | 506 tests passed; content lint and `git diff --check` passed |
| 2026-11-28 | Scenario path and grading audit | Corrected 24 scenario assertions that named nonexistent starter jobs. Repaired another nested-expression path and YAML starter, artifact name matching, keyless role checks, secret handling, rollout ordering and rollback, duration, timeout, and recovery governance. Added known-good and wrong repairs through the scenario engine for 12 affected exercises. Content lint now catches missing starter job references. | 519 tests, content lint, and `git diff --check` passed |
| 2026-11-28 | M3 fixture completion and M1 quiz outcome | Added known-good and plausible wrong repairs for the remaining scenario IDs, and tightened checks across Chapters 1–15, 20, 22–25. The six action metadata exercises now reject plausible wrong repairs. Quiz outcomes return status and score; quiz history records retries and skips. | 558 tests, content lint, and `git diff --check` passed |
| 2026-11-28 | M1 scenario metrics | Validation attempts, first-try passes, hints, AI hints, and skips now persist per scenario. The section result aggregates those metrics alongside practice and quiz metrics. | 561 tests passed |
| 2026-11-28 | M5 review feedback | Record successful later recall separately from due weak questions. Stats now show first-try accuracy and later recall counts. Due review questions suggest a matching lesson concept, and `lesson` opens the concept chooser without changing chapter progress. | 561 tests passed |
| 2026-11-28 | M4 repeat hints | Chapters 0–3 have authored clues; other quiz questions suggest a related concept after the second wrong attempt. Clues do not reveal the correct option and are counted separately from AI hints. | 561 tests passed |
| 2026-11-28 | M4 foundational fact check | Rechecked Chapters 0–3 against [workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [jobs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-jobs), and [reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows). Corrected runner, queueing, local-action reference, exit-status, and duplicate-run wording. Later modules still need a full review. | 561 tests, content lint, and `git diff --check` passed |
| 2026-11-28 | Validator malformed-input fix | Action metadata with a non-string `runs.using` now yields a validation error instead of raising a Python type error. | 14 validator tests passed |
| 2026-11-28 | M4 Chapter 4 fact check | Corrected PR ref and SHA examples, re-run actor wording, inline `&&`/`||` caveat, and unsupported blanket YAML 1.1 claim. Checked against [contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts), [events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), and [expressions](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions). | Content lint and targeted tests recorded in V2 tracker |
| 2026-11-28 | M4 Chapters 5–9 fact check | Corrected `set-output` removal claim, multiline environment-file advice, runner storage and labels, matrix include/exclude and fail-fast wording, job-container workspace paths, and service health-check limits. Reviewed against official GitHub docs linked in the V2 tracker. | 50 focused tests, content lint and `git diff --check` passed |
| 2026-11-28 | M4 Chapters 10–14 fact check | Corrected cache behavior, artifact naming and retention, release claims, package publishing and metadata tags, and the required-check path-filter example. Repaired a GHCR scenario with no push step and a monorepo push filter missing checkout. Sources are linked in the V2 tracker. | 85 focused tests, content lint and `git diff --check` passed |
| 2026-11-28 | M4 targeted pass Chapters 15–30 | Corrected high-impact factual errors in concurrency, secrets, environment protection, OIDC, CodeQL, action pinning, reusable workflows, Docker action inputs, local act, progressive delivery, telemetry and ARC. Related quizzes and scenarios were aligned; the complete item-by-item review remains open. Sources are linked in the V2 tracker. | 562 tests passed before the final validator fix; focused validator/quality tests and content lint passed after it |
| 2026-11-28 | M6 CLI smoke | Exercised Chapter 0/1 concept navigation, wrong answers, skip and saved quiz resume; exercised lab diff, reset, verify and quit for all six labs at requested widths 80 and 120. | Isolated CliRunner runs exited 0; full PTY journeys and solved lab routes remain open |
| 2026-11-28 | M5 retrieval pilot | Authored Chapter 2's `needs` recall → broken-workflow diagnosis → Module 1 Boss Lab invitation inside due review. Review still does not advance chapter progress, and transfer content has a schema check. | 58 focused CLI/content tests and content lint passed; learner feedback still pending |
| 2026-11-28 | M4/M6 Lab 2 correction and expanded journeys | Replaced unsafe Linux-specific runner deletion in Lab 2 with disk inspection; retained objective ID. Scripted isolated CLI runs completed Chapters 0/1 hands-on with hint, skip and retry, and reached badge screens for six solved labs at 80/120 columns. | 564 tests passed; content lint passed. Real PTY resize and editor journey remain open |
| 2026-11-28 | M6 PTY smoke and Lab 2 check | Actual PTY launch/quit routes for Chapters 0/1 and six labs exited 0 at both widths with lines within the requested width. Lab 2 now rejects echoing `df -h .` without running it. | 40 focused tests and content lint passed; full PTY journey remains open |
| 2026-11-28 | M4/M6 Lab 5 and 6 accuracy | Lab 5 now provides a small synthetic policy check that can actually run; grader checks its presence and the token-to-step wiring. Lab 6 no longer implies static checks prove zero downtime or live metrics. | 40 focused tests, content lint, and direct synthetic script pass/fail checks passed |
| 2026-11-28 | M5/M6 verification closure | M5's delayed recall and optional dependency transfer pass automated checks without advancing chapter progress. Actual PTY journeys at 80/120 completed Chapters 0/1 with practice, hint, skip, wrong-answer retry and completion; all six solved labs reached badges; Lab 1 editor launch rechecked the starter. Earlier isolated routes covered quiz resume and lab diff/reset/verify. | 564 full tests passed; PTY routes exited 0; static and execution limits remain explained in UI |
| 2026-11-28 | M4 deployment/governance wording | Removed zero-downtime and instant-rollback labels from Chapter 27, clarified illustrative deployment scripts and configured environment branch gates, and described ruleset workflows without claiming workflow files are copied into every repository. Chapter 26 now labels author association as a basic filter rather than full authorization; Chapter 30 push-protection wording includes configuration and bypass limits. | 44 focused content and scenario tests passed; content lint and whitespace check passed. GitHub ruleset, secret scanning and workflow docs linked in V2 tracker |
| 2026-11-28 | M4 quiz and key-point alignment | Fixed Chapter 25's fill-blank question asking for a flag when the blank was a filename, Chapter 29's incorrect use of the Four Golden Signals, and conditional claims in Chapters 17, 18 and 24. | 44 focused content and scenario tests, content lint and whitespace check passed; Google SRE source linked in V2 tracker |
| 2026-11-28 | M4 detailed Chapters 15–30 closure | Reviewed concepts, key points, practice tasks, scenario assertions, quiz answers and explanations across Chapters 15–30. Corrected cancel-in-progress wording, local masking claims, environment-gate claims, OIDC diagram, CodeQL sequence, SHA grader, Harden-Runner audit mode, reusable-workflow outputs, Docker practice, ChatOps association filter, rollback grader, and timeout/telemetry wording. Stable IDs retained. | 566 tests passed; content lint and whitespace check passed; direct Chapter 24 practice route passed, old local-kernel answer failed; official sources and limits linked in V2 tracker |


## Remaining acceptance work

- The review concept suggestion uses word overlap and offers a chooser when the suggestion is off. Review the automatic suggestions during manual learner journeys.
- Collect learner feedback on the optional Chapter 2 retrieval path. The automated, fixed-width PTY chapter and solved-lab journeys have passed; a live terminal resize remains V2-01 work.
