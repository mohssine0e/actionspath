# V2 curriculum audit

The tables below preserve the original gap inventory that guided the 2026-11-29 revision. Their “gap” descriptions are historical, not the current task status. All Chapters 1–30 now use an objective-aligned decision practice in place of the listed weak command (31 replacements, with two in Chapter 1). Chapter 0 keeps its two setup commands. All 31 quizzes now have at least eight questions with a foundation → application → transfer progression. Original IDs and points remain stable.

Still open: trial the new practice and quiz difficulty with the maintainer, map every item to a written objective, and audit boss labs against the same skills. Automated correctness of a choice does not prove that it is challenging or that learners can apply it in a real workflow.

## Chapters 0–9

| Chapter | Main skill to demonstrate | Current evidence | Gap and next content change |
|---|---|---|---|
| 0 Prerequisites | Read basic YAML, locate a workflow, interpret command success | `cmd-01`, `cmd-02`, `fix-yaml-syntax`, `q1`–`q5` | Keep as optional setup; check that YAML repair remains the decisive assessment. |
| 1 Workflow anatomy | Identify triggers, jobs, steps and runner assignment | `cmd-01`, `cmd-02`, `fix-missing-trigger`, `fix-missing-runner`, `ch01-q01`–`q05` | Commands inspect files but do not test workflow anatomy. Map each quiz and scenario to a written objective; trial with a new learner. |
| 2 Job dependencies | Predict the result of failed prerequisites and repair `needs` | `fix-circular-dependency`, `fix-undefined-dependency`, four prediction questions and two repair decisions | The ten-question quiz now reaches transfer cases. `cmd-01` (`git log`) remains unrelated and should be replaced in the practice stage. |
| 3 Broken workflows | Diagnose a failed step from a log and repair workflow structure | `fix-step-definition`, `fix-jobs-key`, four log diagnoses and two evidence/repair decisions | The ten-question quiz now reaches cause/evidence/repair transfer cases. `cmd-01` (`git diff`) is a verification tool but does not alone prove root-cause reasoning. |
| 4 Contexts | Select the right context and write a valid expression or branch condition | `fix-nested-expressions`, `enforce-main-branch-condition`, `ch04-q01`–`q04` | `cmd-01` checks a local branch; it does not assess expression evaluation. Add an expression prediction task if learner trial shows the scenario alone is insufficient. |
| 5 Variables and outputs | Trace value scope and step outputs | `fix-missing-step-id`, `migrate-deprecated-set-output`, `ch05-q01`–`q04` | `cmd-01` writes a demo text file; add value-flow reasoning before treating it as mastery evidence. |
| 6 Runner architecture | Choose a runner and valid labels for a job | `fix-invalid-runner-label`, `fix-self-hosted-label-format`, `ch06-q01`–`q-fill-runner-label` | `cmd-01` reports the learner machine's kernel; this is not a GitHub runner assessment. Replace with a runner-selection task. |
| 7 Matrix builds | Expand combinations and reason about `include`, `exclude`, fail-fast | `fix-matrix-context-reference`, `disable-matrix-fail-fast`, `ch07-q01`–`q04` | `cmd-01` only prints local Python version. Replace with a matrix expansion/prediction task. |
| 8 Containers | Distinguish host, job container and Docker action; choose compatible runner | `fix-container-os-compatibility`, `add-container-registry-credentials`, `ch08-q01`–`q-fill-container-image` | `cmd-01` only prints local cwd. Replace with an environment-comparison task using recorded evidence unless controlled execution is available. |
| 9 Service containers | Diagnose service reachability and readiness | `fix-missing-service-port`, `add-postgres-healthcheck`, `ch09-q01`–`q-fill-services-keyword` | `cmd-01` echoes a connection string. Replace with sanitized log/healthcheck diagnosis. |

## Chapters 10–30

These are target skills and current task IDs. A title-level audit identifies weak practice; each replacement still needs a full content and grader review.

| Chapter | Main skill to demonstrate | Current scenario evidence | Practice assessment gap |
|---|---|---|---|
| 10 Cache | Design a useful key and cache dependency strategy | `fix-cache-key-syntax`, `enable-setup-python-cache` | `cmd-01` computes a hash but does not choose a key or restore policy. |
| 11 Artifacts | Move the right artifact between jobs | `fix-missing-needs-on-download`, `fix-artifact-name-mismatch` | `cmd-01` lists local files; use producer/consumer reasoning. |
| 12 Releases | Gate releases and grant minimum required permission | `fix-release-permissions`, `restrict-trigger-to-version-tags` | `cmd-01` lists tags; compare valid and invalid release triggers. |
| 13 Publishing | Authenticate and grant scoped package permission | `fix-ghcr-packages-permission`, `add-docker-login-step` | `cmd-01` reads package metadata; connect metadata to a publish plan. |
| 14 Monorepos | Predict changed-path behavior and conditional jobs | `ignore-documentation-paths`, `add-conditional-job-filter` | `cmd-01` reads git status; use changed-file fixtures to predict runs. |
| 15 Concurrency | Choose cancellation and serialization policy | `enable-pr-cancel-in-progress`, `serialize-production-deploy` | `cmd-01` checks a branch name; reason about two queued runs. |
| 16 Secrets | Keep synthetic secrets out of unsafe command forms and logs | `fix-inline-secret-injection`, `mask-dynamic-api-token` | `cmd-01` prints a masking command; diagnose a sanitized leak fixture. |
| 17 Environments | Select a protected deployment environment and URL | `attach-production-environment`, `add-dynamic-environment-url` | `cmd-01` echoes a target; reason about an approval gate. |
| 18 OIDC | Identify token permission and role configuration for keyless auth | `fix-missing-id-token-permission`, `migrate-to-keyless-role` | `cmd-01` checks local AWS CLI presence; compare credential flows. |
| 19 CodeQL | Put analysis steps and permissions in the right order | `fix-codeql-permissions`, `fix-codeql-step-sequence` | `cmd-01` lists source files; diagnose a scanning failure. |
| 20 Pinning | Distinguish mutable tags from verified immutable references | `pin-action-to-sha`, `add-harden-runner-step` | `cmd-01` prints local HEAD; assess action reference provenance. |
| 21 Reuse | Define and call a reusable workflow with needed inputs/secrets | `fix-missing-workflow-call-trigger`, `add-secrets-inherit-to-caller` | `cmd-01` lists a directory; trace caller/callee data. |
| 22 Composite actions | Define required metadata and invoke a local action | `fix-missing-composite-shell`, `invoke-local-composite-action` | `cmd-01` echoes a filename; inspect actual metadata. |
| 23 JavaScript actions | Match runtime metadata and failure signaling | `fix-deprecated-node-runtime`, `add-core-set-failed-handling` | `cmd-01` prints local Node version; diagnose action runtime evidence. |
| 24 Docker actions | Match Docker metadata, image and runner choice | `fix-docker-action-metadata`, `switch-to-prebuilt-docker-image` | `cmd-01` reads a workflow file; compare metadata and execution context. |
| 25 act | State what local `act` can and cannot prove | `fix-act-runner-image-compatibility`, `mock-environment-secrets` | `cmd-01` checks tool availability; use recorded local results when unavailable. |
| 26 ChatOps | Filter event payloads and authorize a command | `filter-pr-only-comments`, `enforce-chatops-rbac` | `cmd-01` echoes JSON; classify accepted/rejected payloads. |
| 27 Blue-green | Gate switch on smoke tests and select rollback | `enforce-smoke-test-before-switch`, `add-automated-rollback-on-failure` | `cmd-01` echoes a health probe; decide from health evidence. |
| 28 Canary | Adjust traffic according to metrics and rollback conditions | `insert-metric-evaluation-gate`, `add-canary-zero-traffic-rollback` | `cmd-01` echoes weights; choose actions from synthetic metrics. |
| 29 Telemetry | Interpret duration and alert thresholds | `record-step-timing`, `alert-on-slow-pipeline-duration` | `cmd-01` times a local echo; analyze a sample run timeline. |
| 30 Recovery | Plan safe dispatch, rollback and governance | `configure-workflow-dispatch-runbook`, `enforce-production-governance` | `cmd-01` shows CLI help; evaluate a fictional incident plan. |

## Acceptance before replacing content at scale

1. The maintainer reported the first Chapter 2/3 pilot as too easy with too few questions. The quizzes now have ten questions each and three difficulty levels. Trial the revised quizzes as a learner, including wrong answers on transfer items, before treating the new difficulty as validated.
2. Replace the weak practice in one pilot chapter without adding a new mandatory section or changing its exercise ID. Verify pass, plausible wrong answer, skip, resume and mastery behavior through the CLI.
3. Use that result to choose the smallest exercise adapter for Chapters 4–9. Keep scenarios and quizzes that already assess their skill.
4. Review each existing quiz item against the target skill, then document objective IDs and plausible wrong answers before calling the full curriculum audit complete. This map does not yet verify every quiz or boss lab.

The Chapter 2 dependency and conditional-job explanations were checked against [GitHub's workflow syntax reference](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) on 2026-11-29. The new Chapter 3 logs are labeled synthetic teaching fixtures.
