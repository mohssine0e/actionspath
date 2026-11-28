Plan 2 — Execution Fidelity & Assessment Diversity

Historical proposal. The canonical V2 tracker is ACTIONSPATH_V2_MASTER_PLAN.md at the repository root. This draft is retained for its ideas; its milestone order and acceptance criteria are not current implementation instructions.
Status: superseded draft. The canonical V2 tracker decides timing.

Goal
Convert ActionsPath from a YAML-construction tutor into a CI-comprehension tutor, by adding new exercise primitives — each chosen for mechanical verifiability, not pedagogical novelty.

Boundaries
No new chapters. The 30-chapter spine is fine; the gap is inside it.

No semantic content without a verification note. A claim the agent can't cite (docs URL, act run, or repo-verified behavior) doesn't ship.

Framework before content. Every new type lands in the schema first; content fills it after.

Existing behavior preserved. All current scenarios, quizzes, and labs continue to work through the new schema.

Milestones
P2.0 — Exercise schema generalization (framework, no content)
Abstract the exercise as a data structure, not a YAML-editing flow:

text
exercise = {
  prompt:     str,
  mechanism:  enum(yaml_assert | command | numeric | act_execution | mc | reflect),
  validator:  callable(exercise, learner_artifacts) -> {passed, message, evidence},
  state:      optional workspace mutation before/after,
  verify_note: optional citation for semantic claims,
}
Migrate all existing scenarios, practices, and quizzes to mechanism: yaml_assert. Acceptance: full test suite passes; one new exercise type can be authored against the schema without touching core code.

P2.1 — Command-execution primitive (machine-verifiable)
Replace the 7 empty expected_contains practices (Ch 0, 3, 10, 12, 14, 18, 20) with commands that mutate workspace state the grader inspects. Add: a "find the leaked secret" grep exercise (Ch 16) and a yq/jq extraction exercise (Ch 14). Each graded by exit code + stdout + resulting file. Acceptance: every practice rejects an unrelated successful command; passes with equivalent commands.

P2.2 — Numeric primitive (machine-verifiable)
One integer answer per question. Subtypes: matrix job count under include/exclude; critical path through needs; cost estimate (minutes × multiplier); retry-wave count under max-parallel. Target: ~10 questions across Chapters 2, 7, 10, 15, 17. Acceptance: single-integer grading; cannot be gamed by structure.

P2.3 — act-executed labs 2 and 6 (machine-verifiable)
Lab 2 (disk reclaim): the workflow runs under act; pass requires the disk-reclaim step to execute and the matrix/cache steps to be present in the run.

Lab 6 (canary rollback): a toy traffic-switch script runs in-job; a scripted failure injection must trigger the rollback step, and the workflow's exit code must reflect it.

Acceptance: pass/fail requires actual execution. A workflow that merely contains the right YAML does not earn the badge. This directly closes the review's "every scenario is static YAML" finding.

P2.4 — Red-team + verification-note discipline (process, not code)
Two conventions, enforced by CI lint:

Verification notes. Any exercise making a behavioral claim (multiple-choice, predict-outcome, debug-from-log) must include a verify_note citing GitHub docs, an act run, or a repo run. No note → no merge.

Red-team pass. A second agent runs against every new exercise and attempts (a) a wrong solution that passes and (b) a right solution that fails. Any finding blocks merge.

Integrate the hallucination hotspot table (below) into the lint as a checklist. Acceptance: a deliberately-wrong semantic claim fails lint; a wrong-solution-that-passes is caught by the red-team agent before merge.

P3 — Semantic content (gated, human review)
Starts only after P2.4 is in place. Add predict-the-outcome, find-the-line, and debug-from-log questions across ~15 chapters. Agent drafts, red-team agent verifies, you review against the hotspot table. This is the only milestone where your time is the rate limit — accept that, budget for it.

P4 — Full-stack domain anchoring (mechanical, low risk)
Not Java-only. Multi-stack:

Ch 10 (caching): ~/.m2 + pom.xml and ~/.npm + package-lock.json and ~/.composer + composer.lock — one chapter, three cache examples, same concept.

Ch 7 (matrix): Node 18/20/22 × PHP 8.2/8.3 × Java 17/21 — pick one axis per exercise, rotate stacks.

Ch 13 (publishing): ghcr.io with eclipse-temurin:21-jre, node:20-alpine, php:8.3-fpm — three Dockerfile variants.

Ch 19–20 (security): Semgrep + Snyk + CodeQL across Java/JS/PHP; CycloneDX SBOM; Trivy for images.

Acceptance: no chapter is stack-monocultural; each concept appears in at least two ecosystems.

Delivery order
P2.0 (framework) — design in parallel with M1/M3, implement after.

P2.1 + P2.2 (command + numeric) — parallelizable, both self-verifying.

P2.3 (act labs) — one agent, one weekend.

P2.4 (red-team + notes) — must land before P3.

P3 (semantic content) — gated.

P4 (domain anchoring) — anytime after P2.0; lowest risk.

Hallucination hotspots (enforce in P2.4 lint)
Any semantic exercise touching these must carry a verify_note:

pull_request_target checkout ref · fail-fast actual scope · needs + if: always() semantics · permission defaults by repo age · GITHUB_ENV timing vs GITHUB_OUTPUT · matrix exclude/include ordering · YAML on: Norway problem · workflow_run branch context · hashFiles root · required status check name vs workflow name · composite action if scope · concurrency evaluation timing.

The Prompt for the Agent
Copy this as-is once M1 and M3 of Plan 1 are complete (or for P2.0 design, immediately):

text
You are implementing "Plan 2 — Execution Fidelity & Assessment Diversity" for the
ActionsPath project. Plan 1 (M0–M6, in the file "Quality and Learning Improvement")
is corrective; this plan is expansive. Read both before starting.

## Context you must internalize before writing code

- The current project grades exactly ONE skill: "edit YAML to match an assertion."
  Plan 2 adds new exercise *primitives*, not new chapters.
- Authoring cost is now near-zero (you write it). Verification cost dominates.
  Ship only content you can mechanically verify. Defer content you cannot.
- The failure mode we are preventing: plausible, shallow, gameable, green content
  (see the Plan 1 review of 9f1c8b2 — 60/61 scenarios with single assertions,
  Boss Lab 3 awarding a badge for actionlint-rejected YAML). Do not reproduce it.

## Scope, in order

1. P2.0 — Exercise schema generalization. Implement `mechanism` as an enum
   (yaml_assert | command | numeric | act_execution | mc | reflect) with per-mechanism
   validators returning {passed, message, evidence}. Migrate ALL existing content to
   `mechanism: yaml_assert` with zero behavior change. Do not add new content yet.
   Acceptance: full test suite passes; one new exercise of any mechanism can be
   authored without touching core code.

2. P2.1 — Command-execution primitive. Replace the 7 empty `expected_contains`
   practices (Ch 0, 3, 10, 12, 14, 18, 20) with commands that MUTATE workspace state
   the grader inspects (not just echo). Add a "find the leaked secret" grep exercise
   (Ch 16) and a yq/jq extraction exercise (Ch 14). Each must: (a) reject an
   unrelated successful command, (b) pass with at least two equivalent correct
   commands. Acceptance: tests prove both (a) and (b) for each.

3. P2.2 — Numeric primitive. Single-integer answers only. Subtypes: matrix count
   under include/exclude; critical path through needs; cost estimate (minutes ×
   multiplier × rate); retry-wave count under max-parallel. Author ~10 questions
   across Ch 2, 7, 10, 15, 17. Acceptance: each question has a stated verification
   (docs URL, act run, or repo run) in its `verify_note`.

4. P2.3 — act-executed Labs 2 and 6. Lab 2: the workflow must actually run under
   `act`; pass requires disk-reclaim step to execute AND matrix/cache steps to be
   present in the run. Lab 6: a toy traffic-switch script runs in-job; a scripted
   failure injection MUST trigger the rollback step; the workflow's exit code must
   reflect the failure. Acceptance: a workflow containing the right YAML but not
   executing correctly FAILS the badge.

5. P2.4 — Red-team + verification-note discipline. Implement as CI lint:
   (a) every exercise with `mechanism: mc | reflect` or any behavioral claim MUST
       have a `verify_note`; lint fails without it.
   (b) a "hallucination hotspot" checklist is embedded in lint; questions touching
       pull_request_target, fail-fast semantics, needs+always, permission defaults,
       GITHUB_ENV timing, matrix exclude/include, YAML on: Norway problem,
       workflow_run context, hashFiles root, required-check naming, composite if
       scope, or concurrency evaluation MUST cite.
   Acceptance: a deliberately-wrong semantic claim fails lint.

## What you must NOT do

- Do NOT add new chapters. The 30-chapter spine is fixed.
- Do NOT author semantic content (P3) before P2.4 lint is operational.
- Do NOT skip the red-team pass. For every new exercise, run a second pass that
  finds (a) a wrong solution that passes and (b) a right solution that fails. Block
  merge on any finding.
- Do NOT hide what was verified. Every merged milestone reports: which exercises
  are machine-verified, which are semantically-verified (with citation), and which
  remain unverified.
- Do NOT describe a static YAML check as "running the workflow." Plan 1 M6 already
  set this rule; keep it.

## Verification discipline (the core rule)

After each milestone, report three counts:
  - machine-verified exercises (pass/fail is mechanical)
  - semantically-verified exercises (pass/fail is a cited claim)
  - unverified exercises (should be zero at merge)

If unverified > 0, the milestone is not done.

## Acceptance for the whole plan

- Full test suite passes with and without `actionlint` and `act` installed.
- Every exercise in the repository declares a `mechanism`.
- Every exercise with `mechanism: mc | reflect` or a behavioral claim has a
  `verify_note`.
- Labs 2 and 6 fail a workflow that merely contains the correct YAML.
- No chapter is stack-monocultural after P4 (when P4 runs).
- A learner can distinguish, from the UI, "I wrote the right YAML" from
  "I demonstrated the behavior."

## Reporting format for each milestone

  1. Milestone ID + commit range
  2. What changed (files, schema, content count)
  3. Verification report: machine-verified / semantically-verified / unverified
  4. Tests added proving (a) wrong-solution-rejected and (b) equivalent-solution-accepted
  5. What remains unverified and why (if any)
  6. Any hotspot from the checklist the milestone touches, with its citation

Work milestone by milestone. Do not batch. Report after each.
What this plan deliberately does not do
It does not promise a bigger course. It promises a more falsifiable one. That is the engineering move, and it's the right one for a project you may use as a portfolio piece or a stepping stone to DevOps/DevSecOps.

It does not put you back in the author's chair. Your role is verification gatekeeper — review semantic claims against the hotspot table, run the manual learner journey yourself, spot-check what the agents ship. That's ~2 hours per milestone, not a weekend.

It does not chase stack coverage. P4 rotates Java/Node/PHP/Docker across the existing chapters, so no reader feels the course was written for someone else.

The single sentence to hold onto: the plan grows the course only as fast as the red-team agent and you can prove each exercise teaches what it claims. That is the difference between an engineer's next plan and a technician's. You asked for honest — that's it.
