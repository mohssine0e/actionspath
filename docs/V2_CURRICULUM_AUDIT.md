# V2 curriculum audit

This is the working map from chapter skills to the existing learner routes. It records what the course currently tests; proposed tasks are not implemented. Exercise IDs remain stable while changes are evaluated.

## Chapters 0–9

| Chapter | Main skill to demonstrate | Current evidence | Gap and next content change |
|---|---|---|---|
| 0 Prerequisites | Read basic YAML, locate a workflow, interpret command success | `cmd-01`, `cmd-02`, `fix-yaml-syntax`, `q1`–`q5` | Keep as optional setup; check that YAML repair remains the decisive assessment. |
| 1 Workflow anatomy | Identify triggers, jobs, steps and runner assignment | `cmd-01`, `cmd-02`, `fix-missing-trigger`, `fix-missing-runner`, `ch01-q01`–`q05` | Commands inspect files but do not test workflow anatomy. Map each quiz and scenario to a written objective; trial with a new learner. |
| 2 Job dependencies | Predict the result of a failed prerequisite and repair `needs` | `fix-circular-dependency`, `fix-undefined-dependency`, `ch02-predict-dependency-outcome` | New prediction covers the first objective. `cmd-01` (`git log`) is unrelated and should be replaced with a task in the practice stage after pilot feedback. |
| 3 Broken workflows | Diagnose a failed step from a log and repair workflow structure | `fix-step-definition`, `fix-jobs-key`, `ch03-diagnose-test-command` | New diagnosis covers the log objective. `cmd-01` (`git diff`) is a useful verification tool but does not itself prove root-cause reasoning; teach the connection explicitly or replace it. |
| 4 Contexts | Select the right context and write a valid expression or branch condition | `fix-nested-expressions`, `enforce-main-branch-condition`, `ch04-q01`–`q04` | `cmd-01` checks a local branch; it does not assess expression evaluation. Add an expression prediction task if learner trial shows the scenario alone is insufficient. |
| 5 Variables and outputs | Trace value scope and step outputs | `fix-missing-step-id`, `migrate-deprecated-set-output`, `ch05-q01`–`q04` | `cmd-01` writes a demo text file; add value-flow reasoning before treating it as mastery evidence. |
| 6 Runner architecture | Choose a runner and valid labels for a job | `fix-invalid-runner-label`, `fix-self-hosted-label-format`, `ch06-q01`–`q-fill-runner-label` | `cmd-01` reports the learner machine's kernel; this is not a GitHub runner assessment. Replace with a runner-selection task. |
| 7 Matrix builds | Expand combinations and reason about `include`, `exclude`, fail-fast | `fix-matrix-context-reference`, `disable-matrix-fail-fast`, `ch07-q01`–`q04` | `cmd-01` only prints local Python version. Replace with a matrix expansion/prediction task. |
| 8 Containers | Distinguish host, job container and Docker action; choose compatible runner | `fix-container-os-compatibility`, `add-container-registry-credentials`, `ch08-q01`–`q-fill-container-image` | `cmd-01` only prints local cwd. Replace with an environment-comparison task using recorded evidence unless controlled execution is available. |
| 9 Service containers | Diagnose service reachability and readiness | `fix-missing-service-port`, `add-postgres-healthcheck`, `ch09-q01`–`q-fill-services-keyword` | `cmd-01` echoes a connection string. Replace with sanitized log/healthcheck diagnosis. |

## Acceptance before changing the remaining chapters

1. Run Chapters 2 and 3 as a learner; record whether the prediction and diagnosis tasks are clear, too easy, or too hard, including wrong-answer feedback.
2. Replace the weak practice in one pilot chapter without adding a new mandatory section or changing its exercise ID. Verify pass, plausible wrong answer, skip, resume and mastery behavior through the CLI.
3. Use that result to choose the smallest exercise adapter for Chapters 4–9. Keep scenarios and quizzes that already assess their skill.
4. Map Chapters 10–30 with the same evidence standard before calling the full curriculum audit complete.
