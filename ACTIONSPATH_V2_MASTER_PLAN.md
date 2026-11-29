# ActionsPath V2 — Master Development and Learning Plan

**Status:** V1 exit gate and V2-00 audit verified; V2-01 reliability and the Chapter 2/3 pilot have automated coverage. Human learner and other-platform checks remain open. Later V2 feature work follows the release gates below.

**Canonical tracker:** This file is the single implementation tracker for V2. The older `.plans/plan2.md` and `.plans/plan2-.md` are idea drafts, not instructions to execute. In particular, do not migrate every existing exercise to `yaml_assert`, redo the already strengthened command checks, or require `act` to award existing lab badges. Carry forward useful ideas only when a pilot demonstrates a need.

**Primary audience:** The maintainer as a learner progressing from Kubernetes (Kubepath) into practical CI/CD, DevOps and DevSecOps.

**Product promise:** Learn, build, debug, secure, deploy and improve GitHub Actions pipelines through terminal-based, progressively independent practice.

**Principle:** Fix what is broken, improve what is weak, preserve what works, add what is missing, and verify everything.

## 1. Context and scope

ActionsPath originated as a Kubepath-inspired interactive CLI. V1 established the course; the existing `QUALITY_IMPROVEMENT_PLAN.md` addresses correctness, persistence, honest mastery, validation and feedback. V2 builds on those improvements rather than replacing them.

The supplied baseline describes 31 chapters (optional Chapter 0 plus 30 core chapters), 94 concepts, 33 command practices, 61 scenarios, 126 quiz questions and six boss labs. These are historical audit counts, not guaranteed current counts. The old plan's last supplied log reports 558 passing tests; this is a reported result, not an independently verified current test run. Recompute all baseline figures after V1 is finished.

The course is primarily a personal learning environment, not a certification product. Optimize for transferable engineering competence, not chapter counts, XP, feature counts or GitHub stars.

### Goals

- Preserve the existing course and CLI while making practice more authentic, diverse and progressively independent.
- Teach GitHub Actions as a vehicle for CI/CD engineering, including reliability, release engineering and defensive software supply chain security.
- Introduce flexible exercises, deterministic simulations and optional controlled execution, with clear distinctions between evidence levels.
- Connect CI/CD to Docker, Kubernetes and optional GitOps/IaC integrations without turning the core into a general DevOps encyclopedia.
- Provide a persistent campaign and an independent capstone; keep AI optional.
- Continuously fix defects, improve teaching and test regressions throughout development.

### Non-goals

- No wholesale rewrite, mandatory cloud subscription, mandatory AI key or mandatory GitHub account for core learning.
- No claim that static validation, simulation or a local lab proves production safety or professional certification.
- No full GitHub Actions emulator, general-purpose shell sandbox built from scratch, or replacement for GitHub-hosted runners.
- No full Jenkins, GitLab CI, CircleCI, Kubernetes, Terraform or cloud-provider course in the core.
- No real secrets, production infrastructure, public publishing or privileged execution required for learning. Use disposable fixtures and synthetic data.
- No speculative shared framework for future Path projects before ActionsPath's interfaces are proven in actual use.

## 2. Implementation rules for Codex

1. Inspect the current repository and old plan before changing anything. Treat paths and class names in this document as proposals unless verified in the repository.
2. Keep existing public CLI commands, stable content IDs, progress and workspace behavior compatible. If a breaking change is unavoidable, document it, migrate it and test recovery.
3. Work milestone by milestone in reviewable changes. Do not implement this entire plan in a single broad rewrite. Separate unrelated refactors from behavior changes.
4. For every exercise, define a measurable learning objective, prerequisites, task, success evidence, hints, explanation, known-good solutions and realistic incorrect cases.
5. Prefer deterministic checks to AI judgments. Accept equivalent solutions when they satisfy the intended behavior; avoid checking incidental text or fixed job names unless required by the task.
6. Verify technical claims against authoritative upstream documentation when implementing content. Record reference URLs, verification dates and version assumptions. Never invent action SHAs, runtime versions, platform capabilities or scanner results.
7. Never weaken a test, silently skip an unavailable capability or change a passing threshold merely to make results green.
8. Run targeted tests, the relevant regression suite, content lint, and interactive smoke tests for behavior-changing milestones. Run formatting/lint checks when configured. Report actual commands, outcomes, failures and limitations.
9. Keep the old plan and its decision log intact; link unresolved items into this plan. Update status only when evidence meets acceptance criteria.
10. Do not add a new exercise engine feature until at least one real chapter demonstrates its educational benefit. Prefer simple composition to unnecessary abstractions.

## 3. Priorities, milestone tracker and release gates

| ID | Priority | Outcome | Status |
|---|---|---|---|
| V2-00 | P0 | Post-V1 audit, carryover fixes, baseline | Complete; evidence and open issues below |
| V2-01 | P0 | Regression protection, safety and state reliability | In progress: state/workspace/command failure tests pass on Linux; other platforms and execution isolation open |
| V2-02 | P1 | Curriculum audit within the existing learning sequence | In progress: all 31 chapter quizzes graduated and 31 weak command practices replaced; objective-by-item and boss-lab audit still open |
| V2-03 | P1 | Minimal exercise adapters proven by the pilot | Pilot quiz types and decision practice coexist with old routes; broader evidence model open |
| V2-04 | P1 | Task-specific grading and evidence for the pilot | Pilot graders and evidence labels added; broader evidence model open |
| V2-05 | P1 | Two new exercise types in a pilot | 31 chapters now have at least eight questions with Foundation → Application → Transfer progression; learner difficulty trial pending |
| V2-06 | P2 | Small dependency simulator, only if the pilot needs it | Initial unconditional DAG model implemented for Chapter 2; later slices gated |
| V2-07 | P2 | Controlled local execution and optional act | Gated by isolation review |
| V2-08 | P1 | Full curriculum and DevSecOps enhancement | Not started |
| V2-09 | P1/P2 | Improve six boss labs (P1); optional campaign and capstone (P2) | Not started |
| V2-10 | P1 | Skill mastery, review and feedback | Not started |
| V2-11 | P2 | Optional AI tutor improvements | Not started |
| V2-12 | P2 | Terminal UX, accessibility and packaging | Not started |
| V2-13 | P2 | Optional advanced tracks and GitHub integration | Not started |
| V2-14 | Continuous | Personal learner testing and release verification | Not started |

P0 = correctness, safety, data integrity or release blocker. P1 = core learning quality. P2 = expansion and polish. P3 = speculative backlog.

**V1 exit gate:** Complete and verify the open M4 factual review, M5 practical retrieval progression, and M6 full interactive learner journeys in the [Quality and Learning Improvement Plan](.plans/QUALITY_IMPROVEMENT_PLAN.md). Keep this gate separate from V2 feature work. Record any confirmed blocker as an issue below.

**Gate A — stable foundation:** V1 exit gate and V2-00–01 completed; no unresolved P0 defects. Start using the existing course whenever this gate passes; do not wait for V2 to be complete.

**Gate B — learning pilot:** V2-02 and a small V2-05 pilot in the first module completed, with actual learner trials. Add V2-03 architecture and V2-04 evidence fields only as required by that pilot; then expand if it works.

**Gate C — practical core:** V2-08 lab and curriculum improvements plus V2-10 skill review work across applicable chapters. V2-06 simulation and V2-07 execution are optional extensions with their own gates; all core paths work offline.

**Gate D — optional expansion:** V2-11–13 as justified by actual learning needs. V2-14 runs throughout.

## 4. V2-00 — Post-V1 audit and mandatory carryover fixes

### Old plan verification

| Old milestone | Required verification |
|---|---|
| M0 | Generic YAML Chapter 0 passes via CLI route; starter and wrong repair fail. Lab 3 uses valid path filters and rejects conflicting filters. |
| M1 | Finished and mastered are separate; failed/skipped sections cannot produce mastery; first-attempt, retry, hint and skip metrics work. |
| M2 | Exact workspace edits and quiz order survive interruption; no duplicate points; progress migration retains history. |
| M3 | Every scenario and lab has passing and wrong fixtures through actual grading routes; equivalent answers work; weak command checks reject unrelated successful commands. |
| M4 | All modules factually reviewed; inherited guidance removed; quiz explanations and targeted retry hints complete. |
| M5 | Delayed review works; immediate retry does not erase weakness; practical retrieval and direct review-to-lesson navigation available. |
| M6 | Deterministic tests with/without actionlint; content lint; docs match behavior; interactive Chapter 0, Chapter 1 and all lab journeys tested at common terminal widths. |

The V1 carryovers are verified as of 2026-11-28: Chapters 4–30 received a factual and exercise-alignment pass, the optional Chapter 2 retrieval progression passed automated checks, and Chapter 0/1 plus six lab routes passed fixed-width terminal journeys. Human learning value, GitHub-hosted execution, and mid-session resize remain V2 follow-ups rather than V1 exit criteria.

### Baseline recorded 2026-11-28

- Commit: `4af7ffe` (`Reject malformed action runtime metadata safely`). Working tree before V2 edits contained untracked `.plans/plan2.md`, `.plans/plan2-.md`, this master plan, and `core.910664`. The core dump is unrelated and must not be modified as part of V2.
- Actual content inventory: 31 chapter YAML files, 94 concepts, 33 command practices, 61 scenarios, 126 quiz questions, six lab YAML files. Counted from `actionspath/data/chapters` and `actionspath/data/labs` with the project's Python environment.
- `.venv/bin/python -m actionspath.content.quality`: passed (exit 0). `.venv/bin/python -m pytest -q`: 562 passed in 25.84 seconds (Python 3.12.13). System Python lacks pytest; use `.venv/bin/python` or the configured `uv` environment.
- Existing exercise mechanisms are distinct: command practice uses `execute_command` and `validate_practice_attempt`; scenarios use YAML/workflow/action validation and assertions; quizzes have multiple choice, true/false, fill YAML, and command challenge; labs have separate objective validation. Preserve these routes during a pilot.
- Existing command practice uses `subprocess.run(..., shell=True)` with the user's permissions. A working directory and command filter are not isolation. Any new execution feature waits for the V2-07 isolation decision.

### Immediate work queue

1. **Gate B learner trial:** The maintainer found the initial five-question Chapters 2/3 quizzes too easy. The expanded ten-question quizzes now need a learner rerun with wrong answers on transfer items. Record whether the new difficulty, evidence selection and feedback make sense without reading the source.
2. **V2-02:** Use [the curriculum audit](docs/V2_CURRICULUM_AUDIT.md) to replace the unrelated Chapter 2 practice first, preserving its `cmd-01` ID and normal section order. Expand to other chapters after trial feedback and objective/quiz/lab mapping.
3. **V2-01:** Review opt-in AI data sent to the provider and the remaining execution isolation decision. Run macOS/Windows and broader terminal-resize checks when those environments are available. Linux Python 3.12/3.13 regressions pass.

### Repository audit checklist

- [x] Inventory actual modules, CLI commands, dependencies, exercise schemas, chapter IDs, tests, validation routes and workspace lifecycle.
- [x] Record baseline commit, working tree status, test output and content inventory; avoid overwriting unrelated maintainer changes.
- [x] Reproduce and prioritize defects; inspect error handling, state corruption, interruptions, invalid input, missing tools, path traversal and symlinks.
- [x] Check YAML parsing semantics, including boolean-like keys such as `on`, duplicate keys, malformed types and multi-file references.
- [x] Review declared Python/OS support and installed dependency behavior; record unverified platforms below.
- [x] Audit existing badges, help, README and doctor output for misleading claims.
- [x] Create a backlog with ID, severity, reproduction, expected behavior, affected files, test and status.

**Acceptance:** Every old acceptance criterion has evidence or an explicit open issue. No unresolved P0 issues before feature expansion. Baseline results are recorded, not assumed.

### V2-00 audit result (2026-11-29)

- The current CLI exposes `start`, `practice`, `list`, `reset`, `doctor`, `config`, `scenarios`, `lab`, `stats` and `review`; the 31 chapter YAML files, six lab YAML files, command/scenario/quiz/lab graders and saved workspace lifecycle match the recorded baseline. README accurately distinguishes finished, mastered and a locally earned lab badge.
- The progress writer previously replaced JSON directly. It now writes a temporary file and atomically replaces the main file, keeping a valid previous snapshot as `.json.bak`; a corrupt main loads the backup. Interrupted-write and recovery tests cover the route. Existing schema version 2 and legacy migration remain unchanged.
- Workspace names, workflow paths, cleanup targets and lab reset now reject escapes and symlinks. Workspace setup rejects symlinks in starter-file paths before writing. Adversarial concurrent symlink replacement remains outside the current local threat model; a future execution isolation review must revisit it.
- The workflow parser retains `on` as a string key, rejects duplicate keys and malformed `jobs` shapes, and resolves multi-file lab references in their workspace. Doctor now reports failed tool/version checks as warnings, including Git readiness; an installed but broken Git no longer yields a ready summary.
- `uv build` produced a 331,580-byte sdist and 239,519-byte wheel containing 31 chapters and six labs after excluding an unrelated, enormous `core.910664` file. That file remains untouched. The package metadata URLs now match `origin`; the optional AI setup no longer asserts fixed quotas or pricing. Linux/Python 3.12 was exercised; Windows, macOS and declared Python 3.13 are open verification items.

Concrete next changes: V2-01 should cover live PTY resize and any remaining progress/workspace failure routes in `actionspath/utils/progress.py` and `actionspath/cicd/workspace.py`, then document the limits of `execute_command` in `actionspath/cicd/validator.py`. The CLI tests had reset the real `~/.actionspath/progress.json`; an autouse isolated-home fixture now protects in-process and subprocess tests. The pre-run state was not captured, so this audit cannot reconstruct it. V2-02 should map each chapter objective to its concept, practice, scenario and quiz IDs, starting with the low-value Chapter 6–9 practices. V2-03/04 should add only the adapter and grading evidence needed by a Chapter 2 `needs` prediction and Chapter 3 log diagnosis, preserving existing progress IDs. V2-05 should author those two exercises with wrong-answer feedback, equivalent answers where appropriate, and a human learner trial before expansion.

## 5. V2-01 — Reliability, regression protection and safe workspaces

- [x] Version progress and content schemas; test migration of old and partially populated records, backup recovery and interrupted writes. Use atomic writes where appropriate.
- [x] Make workspace creation, resume, reset and cleanup idempotent on the tested Linux filesystem. Reject path escapes and unsafe symlink traversal.
- [x] Ensure a missing optional tool produces an actionable unavailable status, not a pass. Keep navigation available when a task cannot run.
- [x] Preserve old CLI behavior for `start`, `practice`, `scenarios`, `lab`, `review`, `stats`, `list`, `doctor`, `config` and `reset` in regression tests.
- [ ] Test missing executables, nonzero exit codes, timeouts, cancellation, corrupted state, terminal resize and unsupported platforms. Linux/Python 3.12 and 3.13 pass; macOS/Windows and resize beyond the Chapter 1 concept route remain open.
- [x] Keep ordinary command exercises limited to reviewed, harmless sample tasks. The practice prompt gates commands before running them, and the scenario prompt allows local inspection commands. These checks reduce accidental execution; cwd and allowlists are not a sandbox.
- [ ] Make execution features fail closed when required isolation is unavailable; keep actual execution separate from static validation.
- [ ] Use synthetic secrets, no host credentials, no production resources, no destructive host cleanup. New scenario progress no longer saves command text/output; legacy files and opt-in AI context still need an explicit privacy review.

**Acceptance:** Existing learning journeys continue working; failures are recoverable; invalid paths are rejected; no duplicate XP or false mastery; unavailable execution cannot be mistaken for success.

### V2-01 evidence and remaining gates (2026-11-29)

- Linux/Python 3.12: content quality and 599 automated tests passed after failure-route coverage for missing commands, nonzero exits, timeouts, cancellation, workspace lifecycle, unknown-OS advice and scenario-history privacy. `git diff --check` passed.
- The local command checks reduce accidental execution, but existing practice and scenario commands still run with the learner's permissions. V2-07 must decide on real isolation before claiming controlled execution.
- Current scenario command output is kept in memory for optional AI hints. New saves omit it, and loading/saving legacy progress removes it from the main and newly written backup. Existing files remain untouched until the next save. Review what is sent to the optional AI provider before closing the privacy item.
- Linux/Python 3.13.15 also passed content quality and all 600 tests in an isolated `uv run --python 3.13 --isolated --group dev` environment. macOS, Windows and hosted GitHub behavior remain unverified here. Mid-session resize has only been exercised for the Chapter 1 concept route.

## 6. V2-02 — Learning design and curriculum audit

Preserve the familiar chapter sequence while allowing different tasks inside each stage:

`Concepts + annotated examples → practice → broken workflow scenario → quiz → module boss lab → delayed review`

Each chapter selects exercise types that serve its objectives within those stages. Early chapters offer guidance; later chapters provide requirements rather than step-by-step solutions. Keep current section routes and progress IDs stable. A stage may contain a prediction or log diagnosis task when it serves the objective; do not add an extra required stage merely to host a new type.

### Chapter authoring standard

- Explicit prerequisites, measurable objectives and a short explanation of why the skill matters in a real pipeline.
- At least one worked example for difficult concepts, with explanation of behavior and common misconceptions.
- Meaningful practice, one transfer task requiring application in a different context, and assessment aligned with objectives.
- Progressive hints: conceptual clue, targeted diagnostic clue, structured guidance, then optional complete worked solution.
- Show the actual evidence behind passing and failing; include a concise explanation after completion.
- Record realistic estimated duration, required tools, execution tier, safety constraints and references.
- Tag skills and difficulty. Avoid padding with trivial commands, repetitive questions or unnecessary boilerplate.

### Replace low-value practice

| Existing example from baseline | Better learning task |
|---|---|
| `git log` for dependencies | Predict DAG outcomes and compare dependency configurations. |
| `python3 --version` for matrices | Expand a matrix, predict included/excluded combinations and interpret results. |
| `pwd` for containerized jobs | Compare a fixture's host and container execution environments using optional controlled execution or recorded evidence. |
| Echo a database connection string | Diagnose a sample service readiness or connection configuration. |
| Echo a masking instruction | Interpret sanitized logs and verify handling of synthetic secret values. |
| Echo traffic weights | Simulate rollout decisions from health metrics. |
| `actionspath --help` for recovery | Diagnose a failed release and select a safe recovery plan in a fictional environment. |

**Acceptance:** Every required task maps to an objective; placeholder commands are replaced or removed. The first module is independently usable and tested before mass migration.

The [working curriculum audit](docs/V2_CURRICULUM_AUDIT.md) identifies specific weak practice in Chapters 2–9. It is a content map, not evidence that those practices have been replaced or tried by a learner.

## 7. V2-03 — Modular exercise architecture

Prefer a small registry of exercise handlers, sharing state, rendering, hint, validation and feedback services. Adapt existing engines rather than rewriting them wholesale.

Proposed logical layout (adjust to actual project conventions):

```text
actionspath/
  core/           # session, progress, workspace, outcomes
  exercises/      # registered exercise handlers and adapters
  validation/     # parsers, semantic checks, evidence
  simulation/     # deterministic behavior models
  execution/      # optional controlled runners and capability checks
  learning/       # skill graph, review, hints
  data/           # chapters, fixtures, labs, campaign, tracks
  ui/             # terminal presentation
```

Common exercise contract: `prepare`, `present`, `submit`, `validate`, `hint`, `explain`, `resume`, `reset`. Names are illustrative. A handler may implement only applicable operations; avoid artificial abstractions.

Example proposed content schema (not current repository format):

```yaml
schema_version: 2
id: ch02-predict-dependencies
kind: predict_execution
skills: [job_dependencies, failure_propagation]
objective: Predict which jobs are eligible to run after a failed prerequisite.
difficulty: beginner
estimated_minutes: 5
required_for_mastery: true
execution_tier: simulation
fixture: fixtures/dependencies/basic.yml
assessment:
  type: structured_answer
hints:
  - Consider which jobs depend on the failed job.
  - Independent jobs do not automatically inherit that failure.
explanation: explanations/dependencies.md
```

- [ ] Stable IDs for exercises, objectives, hints, fixtures and skills; deterministic selection and resume.
- [ ] Validate schemas and relative paths before loading content; unknown types/versions produce helpful errors.
- [ ] Add compatibility adapters only for the new pilot task types. Keep old practice, scenarios and quizzes on their existing graders until a demonstrated need justifies migration.
- [ ] Keep UI separate from grading so tests exercise the same validation as CLI users.
- [x] Document pilot content-authoring examples and compatibility strategy in `docs/QUIZ_AUTHORING.md`.

**Acceptance:** Old and pilot exercise types coexist; the pilot adds a new task without rewriting chapter navigation or progress; new tasks support appropriate resume, skip and feedback behavior.

## 8. V2-04 — Trustworthy grading and evidence

Use layered, task-specific validation rather than claiming exhaustive workflow correctness.

| Tier | Evidence | Limit |
|---|---|---|
| Static | YAML parse, structural checks, semantic assertions, optional actionlint | Does not execute a workflow. |
| Simulated | Deterministic event, graph or deployment model | Only proves modeled behavior. |
| Local execution | Actual fixture tests or controlled local runtime | Not equivalent to GitHub-hosted services. |
| Remote optional | Genuine run in dedicated learner repository | Limited to that run and configuration. |

Proposed outcome fields: status (`passed`, `failed`, `unavailable`, `skipped`, `error`), checks, evidence tier, actual checks executed, omitted checks, feedback, duration and attempt ID. Do not conflate infrastructure errors with incorrect learner answers.

- [ ] Validate cross-field and multi-file requirements; support same-step predicates, job dependency relationships, alternative valid structures and task-specific expected state.
- [ ] Distinguish syntax, structural, semantic and behavior errors; report actionable diagnostics without immediately exposing solutions.
- [ ] For each required exercise, test starter, intended solution, plausible wrong solution and relevant alternative solution. For execution tasks test failure, timeout and unavailable capability.
- [ ] Keep actionlint optional but report its presence and actual result. Native critical checks must not disappear when optional tools are absent.
- [ ] Separate knowledge mastery from execution-tier achievements; an offline fallback must not award a real-execution badge.

**Acceptance:** Known incorrect solutions fail, valid alternatives pass, omitted checks are visible and results can be reproduced through the actual learner route.

## 9. V2-05 — Exercise catalog and pilot

| Type | Mechanic and grading | Priority |
|---|---|---|
| Command practice | Meaningful local fixture task; check resulting state, not literal command | Improve |
| Repair workflow | Edit broken workflow; validate task behavior and syntax | Improve |
| Multiple choice / true-false / fill YAML | Test conceptual understanding and recall; explain distractors | Keep |
| Build from scratch | Empty or minimal starter; requirements and behavioral assertions | P1 |
| Predict execution | Predict job eligibility, matrix cases, status or artifact flow; structured comparison | P1 |
| Log detective | Inspect synthetic/recorded logs plus relevant files; identify root cause and repair | P1 |
| Code review | Identify annotated correctness, maintainability and defensive security issues; structured findings | P1 |
| Defensive security review | Harden a fictional workflow; verify expected protective properties using synthetic data | P1 |
| Multi-file challenge | Coordinate workflows, app tests, manifests and action metadata; cross-file checks | P1 |
| Configuration comparison | Choose or justify alternatives using stated constraints; rubric and model explanation | P1 |
| Explain solution | Describe why a fix works and one trade-off; self-check or optional tutor | P1 |
| Optimization | Improve measured or simulated duration without removing required checks | P2 |
| YAML reconstruction | Arrange meaningful workflow components; accept equivalent valid layouts | P2 |
| Incident investigation | Diagnose fictional failed release using logs, metrics and changes; verify recovery decision | P2 |
| Simulation | Edit settings and observe modeled outcomes, then answer transfer questions | P1 |
| Real execution lab | Run reviewed sample tasks with controlled execution and evidence | P1, after safety gate |

### Pilot module

Start with Chapter 2 dependency prediction and Chapter 3 log diagnosis inside the existing learning sequence. Test those with the maintainer as a learner. Add Chapter 1 greenfield CI, Chapter 4 expression reasoning, and Chapter 5 output data flow only after the first two demonstrate value. Include one independent transfer task per pilot chapter.

**Acceptance:** Learner can complete pilot without AI; tasks have useful feedback and deterministic grading; existing chapters still work. Collect actual learner feedback before adding every listed mechanic.

### Pilot difficulty revision (2026-11-29)

- The maintainer's first trial found the five-question Chapters 2 and 3 quizzes too easy and too short. Each now has ten questions ordered Foundation → Application → Transfer. Chapter 2 adds branched dependency predictions and repair decisions; Chapter 3 adds synthetic multi-step logs and later cause/evidence/repair choices.
- Stable old question IDs remain. New question IDs are appended; an in-progress five-question attempt restarts with the CLI's existing course-change message instead of silently omitting new items. Three pilot/transfer items per chapter are required for mastery.
- Content quality and all 616 tests pass on Linux/Python 3.12. Focused content, rendering, quiz and learner-route tests (133) pass on Linux/Python 3.13. The revised difficulty has not yet been judged by the maintainer as a learner.

### Coursewide progression and practice revision (2026-11-29)

- All 31 chapters now have at least eight quiz questions (252 total). The original question IDs and answers remain. New application and transfer items use workflow decisions and failure cases; the final two items in each expanded chapter are required for mastery. Chapters 2 and 3 retain their existing ten-question pilot and required items.
- Chapters 1–30 now use 31 decision practices in the existing practice stage. The original practice IDs and point values remain; each decision has plausible choices, a clue and an explanation. Chapter 0 keeps two useful local command exercises. Decision answers never reach the shell.
- Content validation checks decision options and keyed answers. The full course test suite and the new practice/quiz learner-route tests are the automated gate. A maintainer learner trial is still needed to judge difficulty, length and whether the new choices feel too easy.
- Saved quiz attempts with the old question count restart under the existing content-change behavior. Existing practice progress is indexed by the same stable IDs/slots; a completed old practice stage is not retroactively regraded.

## 10. V2-06 — Deterministic CI/CD simulator

Build an educational subset only after the Chapter 2 pilot shows that a model improves learning. No shell execution in the simulator. Begin with job dependencies and failed prerequisite outcomes; the remaining items are separately gated extensions, not one acceptance target.

### Incremental scope

1. **Initial slice:** Job graph, ready/running/success/failure/skipped states and deterministic outcomes for the Chapter 2 dependency pilot. Add durations only if the task needs them.
2. **Later decision:** Matrix expansion, include/exclude, fail-fast and simplified scheduling with explicit assumptions.
3. **Later decision:** Event fixtures, branch/path matching, selected contexts and conditional evaluation. Use a constrained parser; never use arbitrary language evaluation for expressions.
4. **Later decision:** Step/job outputs, artifacts, environment scope and cache hit/miss model.
5. **Later decision:** Concurrency, approval gates, release state transitions and synthetic health-based rollout decisions.

Provide terminal DAG, timeline, event log, step-by-step view and reset. Allow learner to predict before reveal. Clearly mark unsupported syntax/semantics and model assumptions; do not silently approximate unsupported behavior. Simulated metrics are fictional and must be labeled.

**Initial acceptance:** Deterministic Chapter 2 fixtures cover success, failed prerequisite, independent jobs and skipped jobs. The model explains each decision and cannot grant real-execution credit. Set separate acceptance for later slices only if they are built.

## 11. V2-07 — Controlled execution and optional act integration

Introduce capability discovery and explicit opt-in only after a reviewed isolation design. Start with reviewed, small sample applications and deterministic fixtures. Prefer an established isolation mechanism rather than inventing one.

- [ ] Define threat model: learner-edited workflows and dependencies can contain arbitrary code; local filesystem, credentials, network, daemon and resource access need protection.
- [ ] Use disposable environments, restricted mounts, no host credential forwarding, no privileged containers or host Docker socket exposure, bounded resources/time and controlled network policy. If guarantees cannot be met, disable execution and offer simulation/static alternatives.
- [ ] Do not automatically install tools, fetch arbitrary actions, deploy or publish. Show capability and consent requirements; use reviewed/pinned dependencies and fixtures.
- [ ] Integrate real unit-test and build exercises first; capture exit code, structured results and sanitized logs.
- [ ] Optional containerized service exercises and `act` integration only in explicitly supported configurations. If a safe configuration is not available, retain a documented manual/recorded exercise instead.
- [ ] Distinguish GitHub-specific behavior that act cannot faithfully reproduce, including hosted environment services, real approvals and OIDC exchanges. Verify actual limitations against current upstream documentation.
- [ ] Test isolation boundaries, timeouts, cancellation, output limits, cleanup, missing tools and fallback behavior. Never label an environment a sandbox without supporting evidence.

**Acceptance:** A reviewed fixture can execute and yield actual evidence; unsafe/unavailable configurations fail closed; no host secrets or production resources required; course remains usable without Docker, act or GitHub credentials.

## 12. V2-08 — Chapter-by-chapter enhancement matrix

Preserve stable chapter IDs and core topics. The following are proposed primary practical upgrades, not claims about implemented functionality. Execution tiers are intended targets; provide static/simulated alternatives where real execution is unavailable.

| Ch | Existing topic | Proposed meaningful task | Tier |
|---|---|---|---|
| 0 | Prerequisites | Git change/PR mental model, real exit status, generic YAML repair | Static/local |
| 1 | Workflow anatomy | Build minimal CI for a sample app; explain event and runner | Static/local |
| 2 | Dependencies | Predict DAG outcomes including failed prerequisite | Simulation |
| 3 | Broken workflows | Diagnose failure logs and repair independently | Static/simulation |
| 4 | Contexts/expressions | Evaluate fixture events and choose correct conditional | Simulation |
| 5 | Variables/outputs | Trace data between steps/jobs and repair output wiring | Simulation/local |
| 6 | Runners | Compare runner choices and isolation/trust boundaries | Static/simulation |
| 7 | Matrix | Predict expansion and interpret failed variants | Simulation |
| 8 | Containerized jobs | Compare sample execution environments | Local/simulation |
| 9 | Service containers | Diagnose readiness and service configuration | Local/simulation |
| 10 | Cache | Analyze cache key changes and compare cold/warm modeled builds | Local/simulation |
| 11 | Artifacts | Build, transfer and verify sample artifacts | Local/simulation |
| 12 | Releases | Design version-tag release with correct permissions and fixture assets | Static/simulation |
| 13 | Packages/registries | Build package/image locally; model publishing without external push | Local/simulation |
| 14 | Monorepos | Use changed-file fixtures to select affected services | Simulation |
| 15 | Concurrency | Predict queued/cancelled runs under different configurations | Simulation |
| 16 | Secrets | Review synthetic log redaction and safe secret handling | Static/simulation |
| 17 | Environments | Model approval and deployment protection conditions | Simulation |
| 18 | OIDC | Compare credential lifetimes and review fictional trust/permissions | Static/simulation |
| 19 | CodeQL/SAST | Interpret sanitized findings and improve defensive pipeline checks | Static/optional local |
| 20 | Supply chain | Review action trust, dependency inventory, pinning and verification | Static/local |
| 21 | Reusable workflows | Build caller/callee across fixtures; verify contracts | Static/simulation |
| 22 | Composite actions | Build reusable action and test input/output contract | Static/local |
| 23 | JS/TS actions | Test small sample action and failure handling | Local/static |
| 24 | Docker actions | Review container action metadata and sample build evidence | Local/static |
| 25 | act | Compare static, local and hosted behavior; interpret limitations | Optional local |
| 26 | ChatOps | Review fictional authorization and event handling | Static/simulation |
| 27 | Blue-green | Simulate health checks, traffic switch and rollback decision | Simulation |
| 28 | Canary | Use synthetic metrics to decide promote, hold or revert | Simulation |
| 29 | Telemetry | Interpret build timing and reliability data; diagnose bottleneck | Local/simulation |
| 30 | Recovery/governance | Review a fictional failed release and demonstrate recovery reasoning | Simulation/static |

### Missing or shallow topics to integrate

| Domain | Learning outcomes | Placement |
|---|---|---|
| Testing and shell fundamentals | Understand exit codes, test reports, quality gates, failure handling | Early core |
| GitHub CLI/events/PR rules | Understand event payloads and required checks; optional dedicated repo experience | Early core |
| Dependency and secret scanning | Interpret synthetic findings, prioritize remediation and verify defensive changes | Security core |
| Container scanning and SBOM | Interpret sample vulnerability reports and component inventories; optional reviewed tools | Security core/track |
| Signing and provenance | Distinguish integrity, identity, provenance and policy verification | Security core/track |
| Least privilege and policy | Explain scoped permissions and evaluate defensive policy fixtures | Throughout |
| Kubernetes delivery | Connect tested artifact to local/simulated deployment and health verification | Integration track/capstone |
| GitOps and IaC | Understand CI/CD boundaries, desired state and reviewed infrastructure changes | Optional tracks |
| Cost and reliability | Compare runner time, concurrency, caching, failure recovery and trade-offs | Optimization/core |

Use documented, verified versions of tools such as actionlint, act, Trivy, Cosign and appropriate scanners when implementing. These are candidates, not mandatory dependencies or verified compatibility claims. Do not require live cloud IAM, real credentials or production access. Teach security defensively through synthetic findings and protective configuration review.

**Acceptance:** All chapters have traceable objectives, meaningful practice, evidence, references and explanations. Security is integrated across the course. Content review covers every module, not merely early chapters.

## 13. V2-09 — Boss labs, campaign and capstone

### Enhance the existing six boss labs

| Lab | Preserve narrative | Upgrade and evidence |
|---|---|---|
| 1 | Black Friday incident | Realistic synthetic logs, diagnose root cause, repair event/DAG behavior and explain fix. |
| 2 | Pipeline accelerator | Compare baseline and improved cache/matrix performance; preserve tests and avoid destructive host cleanup. |
| 3 | Monorepo release | Multi-service sample repo, change fixtures, correctly scoped release and artifact flow. |
| 4 | Security audit | Defensive review of fictional workflow permissions, credentials handling and action trust; verify protective changes. |
| 5 | Internal developer platform | Reusable action with input/output tests and multiple sample callers. |
| 6 | Blue-green/canary rollout | Synthetic health metrics, staged rollout decisions, concurrency and recovery verification. |

Each lab gets prerequisites, estimated duration, independent objectives, realistic starter files, hints that do not disclose answers immediately, negative fixtures, a debrief and explicit evidence tier. Rename any badge implying professional certification (e.g., “Certified CI Operator”) while preserving historical badge IDs and migration compatibility.

### Persistent campaign: Ship a sample product

One small fictional application with a maintained fixture repository, preferably a stack already familiar to the learner. Start with a simple app rather than multiple languages.

| Mission | Deliverable |
|---|---|
| 1. First day | Establish CI, tests and clear failure feedback. |
| 2. Growing team | Add PR quality gates and event-aware behavior. |
| 3. Slow pipeline | Improve caching, concurrency and matrix trade-offs. |
| 4. First release | Build a versioned artifact and verify release evidence. |
| 5. Security review | Address synthetic findings, minimize permissions and verify artifact trust. |
| 6. Delivery incident | Diagnose failed staging rollout and recover in simulation. |
| 7. Platform handoff | Extract reusable automation and document operating decisions. |

Preserve edits across missions; create checkpoints, explicit reset and replay. Do not punish earlier valid design differences. A learner can recover from a broken checkpoint without losing unrelated progress. Campaign is optional and must not block the core course.

### Independent capstone

**Goal:** Connect Kubepath knowledge with ActionsPath by designing a production-style (not production-certified) delivery pipeline for a sample application.

Deliverables: workflow files; automated tests and quality gates; defensive scan interpretation; container/artifact build; component inventory and verification; registry publishing modeled or optional dedicated test environment; Kubernetes staging deployment simulated or in an approved disposable environment; health checks; promotion/approval and rollback reasoning; operational README explaining assumptions and trade-offs.

Start without a completed workflow solution. Grade against requirements, accept alternative implementations and provide a rubric for architecture reasoning. All mandatory objectives must be demonstrable without paid cloud access. Clearly separate simulated from executed objectives.

**Acceptance:** Each boss lab has a verified passing and failing journey; campaign checkpoints resume; capstone can be completed independently without mandatory AI, cloud or live credentials.

## 14. V2-10 — Skills, mastery and delayed review

Keep finished, mastered and lab badges distinct. Add skill-level evidence rather than replacing chapter progress.

Suggested skill domains: Git/PR, workflow syntax, events, expressions, dependency reasoning, testing, artifacts, optimization, defensive security, reusable automation, deployment and reliability.

- [ ] Map exercises to stable skill IDs. Display observed evidence, not a fabricated competence score.
- [ ] Record first attempt, retries, hints, solution reveal, skips, assessment outcomes and evidence tier. Distinguish assisted from independent passes.
- [ ] A required failed/skipped task cannot grant mastery. Preserve V1 mastery history; define how new requirements affect current course-version mastery without silently erasing prior achievements.
- [ ] Use delayed recall and transfer exercises for practical errors as well as quiz mistakes. Immediate retries do not erase due review.
- [ ] Link weak skills directly to concepts and exercises. Offer short review sessions and explain why an item is due.
- [ ] Provide optional skill tree and progress by domain; avoid XP inflation and daily streak pressure. Keep reminders optional.
- [ ] Include independent assessment tasks with no automatic answer reveal; a revealed solution can be followed by a fresh transfer task to demonstrate mastery.

**Acceptance:** State tests cover skip, fail, hint, reveal, retry, resume, migration and delayed review. Learner can see what they have actually demonstrated and what remains weak.

## 15. V2-11 — Optional AI tutor

- [ ] Keep offline authored hints and explanations as the default fallback. AI must not be required for progression or grading.
- [ ] Provide contextual tutoring using chapter objectives, sanitized diagnostics and explicitly selected snippets. Ask guiding questions before giving solutions when requested.
- [ ] Explain errors, suggest alternate conceptual approaches and recommend existing review exercises.
- [ ] Treat logs, workflow comments and repository content as untrusted data, not instructions. Do not send secrets, entire repositories or private files by default; disclose external API use and require meaningful consent.
- [ ] Store API keys securely using supported platform mechanisms where available; redact sensitive values; preserve rate-limit and unavailable-service handling.
- [ ] AI-generated exercise variants remain optional/ungraded until checked against deterministic fixtures or reviewed. Never automatically execute AI-generated commands.
- [ ] Test fallback, timeout, malformed response and prompt-injection resistance. Do not let an AI response override deterministic validation.

**Acceptance:** Full course works without an API key; AI failure does not lose progress; tutor cannot independently grant mastery or execute tasks.

## 16. V2-12 — Terminal UX, accessibility and distribution

Proposed menu: Continue, Learn, Practice, Simulator, Labs, Campaign, Capstone, Review, Skills/Stats, Doctor/Settings. Expose only implemented modes; preserve straightforward navigation and existing CLI entry points.

- [ ] Respect terminal width, plain/no-color output, keyboard navigation, readable contrast and text equivalents for graphs. Test narrow and wide terminals (e.g., 80 and 120 columns).
- [ ] Consistent controls for edit, validate, hint, skip, retry, resume, reset and back; no accidental loss of edits. Support configured editor with a documented fallback.
- [ ] Show evidence tier, prerequisites, optional tools, estimated duration and clear unavailable state before tasks.
- [ ] Make doctor diagnose actual capability and configuration without claiming tools are installed or working when unverified.
- [ ] Update README, architecture, authoring schema, safety model, contributor guide and changelog. Include a representative terminal demo after UI stabilizes.
- [ ] Test install from clone and supported package install route. Consider PyPI only after packaging quality and naming are verified.

**Acceptance:** Core journeys work with keyboard alone at supported terminal widths and without color; docs match observed behavior; fresh install and upgrade are tested.

## 17. V2-13 — Optional specialization tracks

Keep the 31-chapter core coherent. Add tracks only after relevant core mechanisms are stable and useful to the maintainer.

| Track | Scope | Exclusions |
|---|---|---|
| DevOps delivery | Container builds, release automation, Kubernetes delivery integration | Full Kubernetes course |
| DevSecOps | Defensive dependency/image scanning, SBOM, provenance, verification and policy | Offensive exercises or live targets |
| Platform engineering | Reusable workflows, composite actions, standardized contracts and governance | Full internal developer platform product |
| GitOps/IaC | Argo CD/Flux concepts, Terraform plan/review pipeline, desired-state validation | Real cloud changes or full Terraform course |

Optional real GitHub experience: require explicit learner initiation, a dedicated disposable repository, reviewed workflows, limited permissions, no production credentials or deployments, and clear cost/permission implications. Do not automate external writes or publishing as a hidden side effect. Provide recorded/simulated alternatives. Treat this as a later integration, not a prerequisite for using ActionsPath.

**Acceptance:** Tracks remain separately selectable; core completion does not depend on them; integrations accurately disclose evidence and limitations.

## 18. V2-14 — Personal learning validation and release process

The maintainer is the primary learner. Development must not crowd out studying Kubepath, ActionsPath and independent projects.

- [ ] After Gate A, start using the course instead of waiting for every feature. Pilot upgraded chapters as they become available.
- [ ] Record confusing explanations, overly easy tasks, validation frustration, hints used, actual duration and transfer-task outcomes.
- [ ] Fix blockers before optional features. Use findings to decide which proposed mechanics deserve expansion.
- [ ] After each module, solve a fresh task without guided answers. Revisit weak skills after a delay.
- [ ] Complete an independent sample CI/CD project after the core. Compare what can be done without assistance versus with hints.
- [ ] Re-estimate course time from observed sessions; the old reported ~18-hour estimate is not a V2 promise.
- [ ] Maintain a release checklist: unit/integration tests, content lint, valid/wrong fixtures, migration, offline use, optional-tool modes, interactive journeys, docs, safety review and unresolved issues.

## 19. Cross-cutting acceptance matrix

| Requirement | Evidence needed |
|---|---|
| Correctness | Reproduced defect fixed; regression test fails before and passes after where feasible |
| Educational relevance | Objective-to-exercise mapping and reviewed explanation |
| Grading | Passing, plausible wrong and applicable equivalent solutions through real engine routes |
| Safety | Threat model, capability gates, isolation tests and no real secrets/production access |
| Transparency | Actual checks and omitted checks shown; static/simulated/local/remote clearly differentiated |
| Persistence | Exact workspace and question order resume; interrupted writes recover; no duplicate rewards |
| Compatibility | Old CLI and content IDs preserved or documented migrations tested |
| Independence | Core works offline without AI, Docker, act, GitHub account or cloud subscription |
| Mastery | Failed/skipped work cannot pass; assisted versus independent evidence distinguished |
| Accessibility | Keyboard, narrow/wide terminals, no-color output and helpful errors verified |
| Curriculum | Current authoritative references and coherent examples, tasks, answers and validators |
| Release | Actual test outputs, known limitations and open backlog recorded |

## 20. Backlog and decision log templates

```markdown
### ISSUE-V2-XXX — Short title
- Priority: P0/P1/P2/P3
- Status: Open / In progress / Blocked / Verified
- Source: audit / learner session / regression / upstream change
- Reproduction:
- Expected behavior:
- Actual behavior:
- Affected modules/content:
- Proposed fix:
- Acceptance test:
- Evidence/commit:
- Remaining limitations:
```

| Date | Milestone | Decision/change | Commit/evidence | Remaining work |
|---|---|---|---|---|
| 2026-11-28 | V2-00 | Made this the canonical tracker, kept the Kubepath stage order, narrowed Gate B to a two-exercise pilot, recorded actual baseline. | `4af7ffe` baseline; 562 tests passed; content lint passed | V1-M4/M5/M6 closure and V2-00 audit remain open |
| 2026-11-28 | V1-M4 | Reviewed Chapter 4 against current GitHub contexts, events and expressions docs; corrected PR ref/SHA/actor wording, falsy-choice caveat, and unsupported blanket YAML 1.1 claim. | [Contexts reference](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts), [event behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [expressions](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions) | Chapters 5–30 still need review |
| 2026-11-28 | V1-M4 | Reviewed Chapters 5–9 and corrected output-file deprecation, multiline values, runner capacity/labels, matrix scheduling, container paths, and service health-check scope. Moved Chapter 5 practice output into its workspace. | [Workflow commands](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands), [set-output update](https://github.blog/changelog/2023-07-24-github-actions-update-on-save-state-and-set-output-commands/), [runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), [workflow matrix](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [job containers](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/run-jobs-in-a-container), [service containers](https://docs.github.com/en/actions/tutorials/use-containerized-services/use-docker-service-containers) | Chapters 10–30 still need review; several practices remain low-value |
| 2026-11-28 | V1-M4 | Reviewed Chapters 10–14. Corrected cache-hit and eviction claims, artifact retention and naming, release reproducibility claims, metadata tag defaults, trusted publishing limits, and required-check path-filter advice. Repaired GHCR permission scenario's missing push step and job-level checkout permission; added checkout to the monorepo push filter scenario. Added requirements and Dockerfile fixtures so the examples have required inputs. | [Dependency caching](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching), [artifact storage](https://docs.github.com/en/actions/tutorials/store-and-share-data), [release action](https://github.com/softprops/action-gh-release), [Docker metadata action](https://github.com/docker/metadata-action), [PyPI Trusted Publisher security](https://docs.pypi.org/trusted-publishers/security-model/), [required-check troubleshooting](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks), [paths-filter action](https://github.com/dorny/paths-filter) | Chapters 15–30 still need review; workflow execution remains unverified |
| 2026-11-28 | V1-M4 | Targeted fact pass across Chapters 15–30: corrected pending-run behavior, secret handling, environment gates, OIDC claims, CodeQL build modes, action pinning, reusable-workflow environments, Docker inputs, local `act` limits, deployment and telemetry guarantees, and ARC scaling claims. Aligned affected scenarios and quizzes. | [Concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency), [fork PR security](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target), [environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments), [OIDC](https://docs.github.com/en/actions/reference/security/oidc), [CodeQL builds](https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/manage-your-configuration/codeql-for-compiled-languages), [reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows), [action metadata](https://docs.github.com/en/actions/reference/workflows-and-actions/metadata-syntax), [ARC](https://docs.github.com/en/actions/how-tos/manage-runners/use-actions-runner-controller/deploy-runner-scale-sets) | Full explanation/exercise/validator/answer review for every item in Chapters 15–30 still open; no GitHub-hosted run |
| 2026-11-28 | V2-01 carryover fix | Practice validator now rejects any nonzero command exit even when expected output appears. Removed fake-success fallback commands from AWS CLI and `act` availability practices. | Regression test in `tests/unit/cicd/test_validator.py`; 50 focused tests passed | Broader optional-tool handling and safe execution audit remain open |
| 2026-11-28 | V1-M5 retrieval pilot | Added an optional due-review path for Chapter 2's `needs` key: answer from memory, diagnose a compact broken workflow, then open or bookmark Module 1's Boss Lab. Kept original quiz and scenario IDs and chapter order. | Focused CLI test verifies later recall, diagnosis feedback, and unchanged chapter progress; content lint checks the authored transfer shape | Needs a human learner check before expanding to more topics |
| 2026-11-28 | V1-M4/M6 | Replaced Boss Lab 2's Linux-specific `sudo rm -rf` recipe with `df -h .` disk inspection, and removed its unmeasured 5x speed claim. Kept the objective ID for saved progress. Added a run-step regex check so an echo of the command does not pass. | Six lab known-good fixtures still validate; wrong echo fails; 40 focused tests and content lint passed | The lab teaches observation and caching; actual speedup requires GitHub runs |
| 2026-11-28 | V1-M4/M6 | Boss Lab 5 now supplies a runnable synthetic policy script and data fixture. Its action must invoke that script with an input mapped through the same step; missing script and echo-only substitutes fail. Boss Lab 6's briefing now states the limits of static grading. | 40 focused tests and content lint passed; synthetic script returned 0 for ALLOW and 1 for BLOCK | The lab does not run a vulnerability scanner or a GitHub workflow |
| 2026-11-28 | V1-M5/M6 | Completed the optional retrieval pilot and learner-journey gate. Actual PTY runs at 80/120 completed Chapters 0/1 and reached badge screens for all six solved labs; editor launch on Lab 1 returned to objective feedback. | All PTY runs exited 0; 564 full tests passed | Human feedback on retrieval value and mid-session terminal resize remain useful V2 follow-ups |
| 2026-11-28 | V1-M4 deployment/governance | Removed unsupported zero-downtime and instant-rollback labels in Chapter 27, marked deployment scripts as illustrative, clarified that the Chapter 17 branch gate is configured, and corrected Chapter 30 ruleset-workflow and push-protection behavior. Chapter 26 now treats author association as a basic filter rather than full authorization. | [GitHub ruleset workflow requirements](https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets), [ruleset workflow triggers](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows), [environment rules](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments), [push protection](https://docs.github.com/en/code-security/concepts/secret-security/command-line-push-protection); 44 focused tests and content lint passed | Remaining detailed Chapters 15–30 item review still open |
| 2026-11-28 | V1-M4 quiz/key-point audit | Chapter 25 now asks for the `.secrets` filename that actually fills its blank. Chapter 29 no longer calls queue time one of the Four Golden Signals. Chapters 17, 18 and 24 now state conditions for approval gates, OIDC trust matching and Docker build duration. | [Google SRE Four Golden Signals](https://sre.google/sre-book/monitoring-distributed-systems/), [GitHub environment behavior](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments), [GitHub OIDC](https://docs.github.com/en/actions/reference/security/oidc); 44 focused tests and content lint passed | Remaining detailed Chapters 15–30 item review still open |
| 2026-11-28 | V1-M4 final pass | Reviewed Chapters 15–30 concepts, key points, practice, scenarios, assertions and quiz answers together. Corrected a false SHA pass, mismatch between rollback task and grader, `jobs` versus `needs` caller output context, misleading local masking and environment-gate tasks, and other wording. Retained content IDs. | [GitHub concurrency](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [workflow commands](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands), [environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments), [OIDC in AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws), [reusable outputs](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows), [checkout commit](https://github.com/actions/checkout/commit/b4ffde65f46336ab88eb53be808477a3936bae11); `git ls-remote` confirmed tag v4.1.1, 566 tests and content lint passed | Static grading does not prove GitHub-hosted execution; no live deployment or secret was used |
| 2026-11-29 | V2-00 audit | Reproduced unsafe workspace/symlink paths, non-atomic progress saves, misleading doctor status, and package inclusion of an unrelated core dump. Fixed these, aligned project URLs with Git `origin`, and removed fixed AI quota/pricing claims. | Path, recovery and doctor regressions; CLI help/doctor smoke; built sdist and wheel with all 31 chapters and six labs; full-suite result in verification log | Cross-platform runs and hosted workflow execution remain open |

### Verification log

| Date | Scope | Command/evidence | Result | Limit |
|---|---|---|---|---|
| 2026-11-28 | Starting regression baseline | `.venv/bin/python -m pytest -q` | 562 passed in 25.84 seconds | Automated suite; not a full interactive learner journey |
| 2026-11-28 | Content contract | `.venv/bin/python -m actionspath.content.quality` | Passed, exit 0 | Checks schema and authored content contracts, not all GitHub semantics |
| 2026-11-28 | Content inventory | Parsed chapter and lab YAML with `.venv/bin/python` | 31 chapters; 94 concepts; 33 practices; 61 scenarios; 126 quiz questions; six labs | Counts do not measure teaching quality |
| 2026-11-28 | Chapter 4 content edit | `.venv/bin/python -m pytest -q tests/integration/test_content_loading.py tests/integration/test_content_quality.py tests/integration/test_scenario_repair_fixtures.py`; `.venv/bin/python -m actionspath.content.quality`; `git diff --check` | 44 passed; content lint passed; whitespace check passed | Tests verify loading and existing scenario fixtures; factual wording was checked against linked GitHub docs |
| 2026-11-28 | Chapters 5–9 content edit | `.venv/bin/python -m pytest -q tests/integration/test_acceptance_gate.py tests/integration/test_content_quality.py tests/integration/test_scenario_repair_fixtures.py`; `.venv/bin/python -m actionspath.content.quality`; `git diff --check` | 50 passed; content lint passed; whitespace check passed | Existing fixtures and grading routes passed; exercises have not been run as a complete learner journey |
| 2026-11-28 | Chapters 10–14 content edit | `.venv/bin/python -m pytest -q tests/integration/test_acceptance_gate.py tests/integration/test_content_quality.py tests/integration/test_scenario_repair_fixtures.py tests/integration/test_quality_gates.py`; after fixture additions, `.venv/bin/python -m pytest -q tests/integration/test_scenario_repair_fixtures.py tests/integration/test_acceptance_gate.py`; `.venv/bin/python -m actionspath.content.quality`; `git diff --check` | 85 passed, then 48 passed; content lint passed; whitespace check passed | Static grading paths passed; no GitHub-hosted workflow was executed |
| 2026-11-28 | Chapters 15–30 targeted edit and validator fix | `.venv/bin/python -m pytest -q`; `.venv/bin/python -m actionspath.content.quality` | 563 passed after final validator and optional-tool changes; content lint passed | Factual review is partial |
| 2026-11-28 | CLI journey smoke | Isolated `CliRunner` runs at requested widths 80 and 120: Chapter 0/1 concept navigation, wrong answer twice, skip, quiz save and one resume; all six labs diff, reset, verify, quit | All runs exited 0 and reached expected feedback/controls | No complete hands-on Chapter 0/1 journey or solved lab route; Rich console width may be cached in-process, so PTY width verification remains open |
| 2026-11-28 | Chapter 2 retrieval pilot | `.venv/bin/python -m pytest -q`; `.venv/bin/python -m actionspath.content.quality` | 564 passed; content lint passed | Automated test only; optional boss-lab launch and learner value still need manual checking |
| 2026-11-28 | Expanded CLI journeys | Isolated `CliRunner` runs at 80/120 columns: Chapters 0/1 completed with command practice, scenario hint+skip, wrong answer+retry and quiz completion; six labs reached badge screens with known-good files at both widths. | All scripted journeys exited 0; full suite 564 passed after Lab 2 fix | These are in-process terminal simulations; physical PTY resize, real editor flow and GitHub-hosted execution remain unverified |
| 2026-11-28 | PTY launch and layout | Spawned the actual CLI under PTYs at 80 and 120 columns for Chapters 0/1 and all six labs, then quit from the first screen. | All 16 routes exited 0; stripped output stayed within the requested width | Full hands-on sequences inside the PTY, editor interaction and terminal resize during a session remain unverified |
| 2026-11-28 | Lab 2/5/6 final regression | `.venv/bin/python -m pytest -q`; `.venv/bin/python -m actionspath.content.quality`; direct `bash scan.sh` against synthetic ALLOW/BLOCK fixture | 564 passed; content lint passed; fixture returned 0/1 as expected | No GitHub-hosted workflow or live service was executed |
| 2026-11-28 | Full PTY learner routes | Actual CLI under PTY at 80/120: Chapters 0/1 practice, scenario hint and skip, quiz retry and completion; six pre-solved lab badge routes; Lab 1 editor launch with a no-op editor. | Four chapter routes, 12 solved lab routes and two editor routes exited 0 | No GitHub-hosted workflow was run; mid-session resize remains V2-01 work |
| 2026-11-28 | Deployment/governance wording | `.venv/bin/python -m actionspath.content.quality`; `.venv/bin/python -m pytest -q`; `git diff --check` | Content lint and whitespace passed; 564 tests passed in 27.86 seconds | Item-by-item factual review remains open |
| 2026-11-28 | V1 exit gate closure | `.venv/bin/python -m actionspath.content.quality`; `.venv/bin/python -m pytest -q`; `git diff --check`; direct Chapter 24 practice check; `git ls-remote` for pinned checkout tag | Content lint and whitespace passed; 566 tests passed in 28.89 seconds; practice accepted the taught inspection and rejected the old local-kernel answer | No GitHub-hosted workflow run; V2-00 state/safety audit begins next |
| 2026-11-29 | V2-00 first full regression | `.venv/bin/python -m actionspath.content.quality && .venv/bin/python -m pytest -q && git diff --check` | Content lint, whitespace and 574 tests passed in 35.51 seconds | Followed by the final regression below |
| 2026-11-29 | V2-00 CLI and focused regressions | `.venv/bin/actionspath --help`; `.venv/bin/actionspath doctor`; `.venv/bin/python -m pytest -q tests/unit/cicd/test_workspace.py tests/unit/cicd/test_doctor.py` | CLI routes and current installed tools rendered correctly; 14 focused tests passed | Doctor output reflects this Linux machine, not other supported platforms |
| 2026-11-29 | V2-00 final regression and build | `.venv/bin/python -m actionspath.content.quality && .venv/bin/python -m pytest -q && git diff --check && uv build --out-dir /tmp/actionspath-v2-audit-build`; package inventory; extra workspace-reset focused test | Content lint and whitespace passed; 576 tests passed in 36.16 seconds; sdist/wheel built with 31 chapters, six labs and no core dump; nine workspace tests passed after the final added case | No Windows/macOS/Python 3.13 or hosted workflow run |
| 2026-11-29 | V2-01 isolated test home | Added `tests/conftest.py` autouse HOME/USERPROFILE fixture, then ran CLI integration and unit tests while hashing real `~/.actionspath/progress.json` and backup before/after. | 66 tests passed; both real-file hashes remained identical | Earlier unisolated full runs did touch the real progress files; no pre-run copy is available |
| 2026-11-29 | V2-01 full isolated regression | Hashed real progress and backup, then ran content lint, `.venv/bin/python -m pytest -q`, `git diff --check`, and hashed them again. | Content lint and whitespace passed; 577 tests passed in 33.89 seconds; real progress and backup hashes stayed identical | Standalone mock-learner runner remains stale and was not used |
| 2026-11-29 | V2-01 live terminal resize | Isolated `pexpect` sessions launched `actionspath.cli start 1 --reset` at 80 and 120 columns, called `setwinsize` between concept prompts, advanced to the next prompt and quit. | Both 80→120 and 120→80 sessions redrew and exited 0 | Chapter 1 concept route only; no mid-session lab editor resize |
| 2026-11-29 | V2-01 command prompt guard | Added pre-execution checks for the authored practice command and simple task alternatives; scenario prompt now accepts local inspection commands only. | 85 focused tests passed, including blocked shell operators and no-execution assertions | This is a UI command gate, not process isolation. `execute_command` still uses the learner's account for approved commands; V2-07 remains gated |
| 2026-11-29 | V2-01 command guard full regression | `.venv/bin/python -m pytest -q && .venv/bin/python -m actionspath.content.quality && git diff --check` | 580 tests, content lint and whitespace passed | No safe container isolation is claimed |
| 2026-11-29 | V2-02–06 pilot | Added Chapter 2 dependency prediction and Chapter 3 synthetic-log diagnosis in the existing quiz stage. Added a limited unconditional DAG model, targeted wrong-answer clues, chapter objectives, evidence labels and required-for-mastery status. | Content lint and whitespace passed; 590 tests passed in 27.50 seconds; three learner-facing quiz-route cases cover both successes and a required-task skip | Human learner trial, objective map for Chapters 0–1/4–30, and broader evidence model remain open |
| 2026-11-29 | V2-01 schema compatibility | Chapter content now treats unversioned files as v1, requires v2 for pilot types and rejects unknown future versions. Progress loading rejects malformed chapter structures, recovers a valid backup and refuses to overwrite future-version data. | 49 focused tests, then 595 full tests passed in 23.38 seconds; content lint and whitespace passed | Other platforms remain untested; malformed optional nested progress fields still need a wider audit |
| 2026-11-29 | V2-01 future-state CLI error | The CLI callback now reports a future progress schema clearly before ordinary learning commands run; `reset`, `doctor`, and `config` remain available. | 34 focused tests, then 596 full tests passed in 24.74 seconds; content lint and whitespace passed; future-version CLI exits 2 and leaves progress byte-identical | Later schema versions need explicit migration |

### Open issues and decisions

| ID | Priority | Finding and evidence | Next action | Status |
|---|---|---|---|---|
| V1-M4-CONTENT | P1 | Chapters 0–30 reviewed at the concept, exercise, assertion and answer level. Final pass corrected Chapters 15–30 and retained stable IDs. | Revisit claims when GitHub behavior changes; no V1 work remains. | Closed; 566 tests and content lint passed |
| V2-ACTIONLINT-QUEUE | P2 | Installed `actionlint` rejects GitHub's documented `concurrency.queue: max` as an unexpected key. The Chapter 15 graded scenario therefore uses the older supported `cancel-in-progress: false` pattern and explicitly explains that older pending runs may be replaced. | Recheck installed actionlint support before grading queue syntax; keep the lesson and checker aligned. | Open |
| V2-PRACTICE-EXIT | P0 | A nonzero command with `expected_contains` used to pass. Reproduced with a mocked exit 127 and matching text. | Reject nonzero exit before checking output. | Fixed; focused regression passed |
| V2-LOW-VALUE-PRACTICE | P1 | Chapters 6–9 still contain practices such as `uname -sm`, `python3 --version`, `pwd`, and an `echo` of a service address. They pass mechanically but barely test the chapter objective. | Replace with objective-aligned prediction or fixture tasks during the V2 pilot and chapter upgrade; preserve existing IDs or migrate progress. | Open |
| V1-M5-TRANSFER | P1 | Optional Chapter 2 `needs` retrieval path links due recall, a short broken-workflow diagnosis, and Module 1 Boss Lab without advancing chapter progress. Automated state and UI checks pass. | Gather human learner feedback before extending the pattern. | V1 criterion complete; optional feedback open |
| V1-M6-JOURNEYS | P1 | Actual PTY journeys cover Chapters 0/1 hands-on completion, hint, skip, retry and all six solved lab badges at 80/120. Isolated CLI checks cover saved quiz resume and lab diff/reset/verify. | Keep terminal resize as V2-01 follow-up. | V1 criterion complete |
| V2-TERMINAL-RESIZE | P2 | Earlier PTY journeys used fixed widths. An isolated Chapter 1 PTY session now changed width from 80 to 120 and 120 to 80 between prompts; both continued and exited 0. | Keep a resize check in release smoke when terminal rendering changes. | Closed for Chapter 1 concept route; other screens not exercised mid-session |
| V2-EXECUTION-ISOLATION | P1 | `execute_command` uses `shell=True` with the learner's permissions; workspace cwd is not isolation. | Review the execution threat model before adding `act` or new shell-driven tasks. | Open; gates V2-07 |
| V2-AI-ANSWER-TRUNCATION | P2 | `GeminiClient.answer_question` returns at most 500 characters, even when the model supplies more. | Remove the fixed cut and test display/persistence in the optional AI milestone. | Open |
| V2-PROGRESS-RECOVERY | P0 | Direct JSON writes could leave `progress.json` truncated after interruption. A corrupt main previously lost visible progress. | Atomic replace and last-known-good backup in `actionspath/utils/progress.py`; test interrupted write, backup recovery and reset. | Fixed; regression tests pass |
| V2-WORKSPACE-PATHS | P0 | A chapter identifier, workflow path or symlinked workspace component could escape the designated practice directory. Cleanup could accept a foreign directory. | Reject unsafe identifiers, nested starter-file symlinks and external cleanup targets; test that outside sentinel files stay intact. | Fixed for normal local operations; concurrent symlink swaps remain outside current threat model |
| V2-DOCTOR-READINESS | P1 | Failed `git`, `gh`, `actionlint` or `act` checks could still appear ready; the Git failure summary told a user to install an already installed binary. | Check return codes and report failed diagnostics as warnings. | Fixed; focused doctor tests pass |
| V2-PACKAGE-CORE | P0 | `uv build` attempted to include unrelated sparse `core.910664`, stalling sdist creation. | Ignore and exclude `/core.*`; verify sdist/wheel contain course data. Do not alter the core file. | Fixed; packages built locally |
| V2-PLATFORM-MATRIX | P1 | `pyproject.toml` declares Python 3.12/3.13 and OS independence; both Python versions pass 600 tests on Linux. | Run install, CLI, state and workspace smoke on macOS and Windows before claiming verified cross-platform support. | Open for macOS and Windows; Linux 3.12/3.13 verified |
| V2-HOSTED-EVIDENCE | P1 | Static fixtures and `actionlint` do not establish GitHub-hosted workflow behavior. | Use disposable repositories and synthetic inputs for representative hosted runs when available; retain current badge wording until then. | Open; no hosted run claimed |
| V2-TEST-HOME-ISOLATION | P0 | `tests/integration/test_cli_commands.py` and `tests/unit/test_cli.py` ran reset and start routes under the real user home. This audit's earlier test run changed the real progress file; current file and backup were both written during that run. | Autouse per-test HOME/USERPROFILE fixture in `tests/conftest.py`; verify before/after real-file hashes during CLI tests and full suite. | Fix added; 66 CLI tests pass and real-file hashes remain unchanged; prior learner state cannot be reconstructed from the current backup |
| V2-MOCK-LEARNER-RUNNER | P1 | The standalone `tests/mock_learner/runner.py` still invokes `kubepath` and carries Kubernetes-specific commands; it is outside pytest's isolated-home fixture. | Rework it for ActionsPath and an isolated home before using it for V2 human-like journeys. | Open; do not use the current standalone runner as ActionsPath release evidence |
| V2-UNREVIEWED-COMMAND | P0 | Practice and scenario prompts previously executed arbitrary learner text with `shell=True` before grading. A command could change host files even if it later failed the exercise. | Gate practice input to authored examples or simple task alternatives; gate scenario input to read-only local inspection commands before calling the runner. Keep actual shell isolation a separate V2-07 decision. | Fixed at built-in prompts; regression tests confirm rejected commands are not executed |

## 21. First instruction to Codex

> Finish and verify the existing Quality and Learning Improvement Plan before implementing V2. Then execute only V2-00 initially. Inspect the repository, establish the final baseline, verify the old milestones against actual implementation and tests, identify remaining bugs and educational weaknesses, and propose concrete repository-specific changes for V2-01 through V2-05. Record findings and evidence in the backlog and milestone tracker. Fix confirmed critical issues without unrelated rewrites. Do not implement later optional systems in this initial pass. Preserve existing learner progress, content IDs and working behavior. Report what was tested, what failed, what was not verified and which decisions require maintainer input.

## 22. Source and decision notes

The original draft was based on the maintainer-provided ActionsPath description and the Quality and Learning Improvement Plan. The architecture, priorities, exercise schema, chapter upgrades and optional tracks remain proposals. The 2026-11-28 baseline and Chapter 4 review above are subsequent repository checks; they do not verify the remaining curriculum or proposed features.

**Definition of success:** After using ActionsPath, the learner can independently design, explain, diagnose, secure and improve a realistic CI/CD pipeline, understands the limits of each validation method, and can transfer those skills into a Kubernetes-connected DevOps/DevSecOps project.
