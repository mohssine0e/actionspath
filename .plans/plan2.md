# PLAN 2 — EXECUTION FIDELITY & ASSESSMENT DIVERSITY

> Historical proposal. The canonical V2 tracker is [ACTIONSPATH_V2_MASTER_PLAN.md](../ACTIONSPATH_V2_MASTER_PLAN.md). This draft is retained for its ideas; its milestone order and acceptance criteria are not current implementation instructions.

**Status:** Superseded draft. Its original proposal began after M1 and M3 of Plan 1. The canonical V2 tracker now decides timing.
**Predecessor:** Plan 1 (M0–M6) is corrective — it fixes false greens, lost work, and dishonest mastery display. Plan 2 is expansive: it generalizes the exercise framework so it hosts more than one primitive, then adds only the primitives that are machine-verifiable.
**One-line thesis:** Authoring cost is now near-zero (AI agents write it); verification cost dominates. The course may grow only as fast as each exercise can be proven to teach what it claims.

---

## GOAL
Convert ActionsPath from a YAML-construction tutor into a CI-comprehension tutor, by adding new exercise primitives — each chosen for mechanical verifiability, not pedagogical novelty — while fixing three daily-friction defects: broken terminal line editing, disappearing AI answers, and ungrounded AI content.

## BOUNDARIES
- **No new chapters.** The 30-chapter spine is fixed (plus Chapter 0). The gap is inside the chapters.
- **No semantic content without a verification note.** Any behavioral claim must cite GitHub docs, an `act` run, or a repo run.
- **Framework before content.** Every new type lands in the schema first; content fills it after.
- **Existing behavior preserved.** All current scenarios, quizzes, and labs must continue working through the new schema.
- **No stack monoculture.** After P4, every concept appears in at least two ecosystems.
- **Introduce tools before use.** Any new CLI tool (`grep`, `jq`, `yq`, `act`) must be briefly introduced with 1–2 concrete examples in that chapter's Concepts before appearing in Practice or Scenarios.
- **Chapter/module summaries.** Add a concise takeaway/cheat-sheet summary at the end of each chapter (and module) listing the key YAML keys, commands, and gotchas.
- **Report what was verified.** Every merged milestone states which exercises are machine-verified, semantically-verified, and unverified.

## FAILURE MODE THIS PLAN PREVENTS
The Plan 1 review of commit `9f1c8b2` diagnosed:
- 60 of 61 scenarios had only a single semantic assertion.
- Boss Lab 3 awarded a badge for a workflow that `actionlint` rejected.
- 7 practices had empty `expected_contains` (tautological checks).
- 13 quiz questions lacked explanations.

That is the AI-agent failure signature: plausible, shallow, gameable, green. Plan 2 must not reproduce it at a larger scale. Every new content unit must be falsifiable — a wrong solution must fail, and an equivalent right solution must pass.

---

## MILESTONES

### P2.0 — Restore terminal line editing and history (P0, can start immediately)
**Problem:** In the learner's environment, arrow keys echo as `^[[A ^[[B ^[[C ^[[D` and Up-arrow does not recall previous input. Readline line editing and history are not active at the app's prompts. This blocks command-execution exercises (P2.2), where typing long `grep` / `yq` commands without history is painful and error-prone.

**Root causes to verify, in order:**
1. A raw-mode single-keypress menu (`[e] [v] [s] [q]`) that does not restore `termios` on exit or on `KeyboardInterrupt`, leaving the next `input()` in raw mode.
2. Missing `import readline` at the app entry point (Linux CPython usually links `libreadline`, but not guaranteed under `pipx`/`uv`/containers).
3. `input()` called inside a Rich `Live`/`Progress` context, racing the redraw thread.

**Do:**
- Import `readline` at startup; persist history to `~/.actionspath/readline_history` with `set_history_length(2000)` and an `atexit` writer wrapped in `try/except OSError`. No-op on Windows where the native console handles arrows.
- Wrap every raw-mode read in a `raw_mode()` context manager whose `finally` calls `termios.tcsetattr(fd, TCSADRAIN, old)`. Add a test that simulates `KeyboardInterrupt` mid-menu and asserts the terminal attributes are restored.
- Audit for `input()` / `Prompt.ask` inside `Live`/`Progress`; stop the display before prompting. Add a regression test with a mocked live display.
- If not `sys.stdin.isatty()`, print a one-line warning explaining that arrow keys and history may not work and suggesting a real terminal or `docker run -it`.
- Extend `actionspath doctor` with two checks: `readline: OK` plus history path, and `sys.stdin.isatty()` with a warning if `False`.

**Acceptance:** Up-arrow recalls previous input at every `input()` and `Prompt.ask`, including after completing a chapter, after a boss lab, and after `actionspath lab <n>`. History persists across process restarts. Simulated `Ctrl+C` during a single-keypress menu leaves the terminal in canonical mode (verified by `stty -a` diff). Piped stdin prints the non-TTY warning once and exits cleanly.

**Why P0:** Without this, every command-execution exercise added later trains the learner to avoid retyping long commands — exactly the habit the exercise is trying to build.

---

### P2.1 — Exercise schema generalization (framework only, no content)
Abstract the exercise as data, not a YAML-editing flow:
```python
exercise = {
    "prompt": str,
    "mechanism": "yaml_assert | command | numeric | act_execution | mc | reflect",
    "validator": "callable(exercise, learner_artifacts) -> {passed, message, evidence}",
    "state": "optional workspace mutation before/after",
    "verify_note": "optional citation for semantic claims",
}
```
**Do:**
- Migrate all existing scenarios, practices, and quizzes to `mechanism: yaml_assert` with zero behavior change.
- Implement per-mechanism validators returning `{passed, message, evidence}`.
- Keep the CLI surface unchanged.

**Acceptance:** Full test suite passes. One new exercise of any mechanism can be authored without touching core code.

---

### P2.2 — Command-execution primitive (machine-verifiable)
Replace the 7 empty `expected_contains` practices in Chapters 0, 3, 10, 12, 14, 18, 20 with commands that mutate workspace state the grader inspects.

**Add:**
- A "find the leaked secret" `grep` exercise (Ch 16), preceded by a brief `grep` intro in Ch 16 Concepts.
- A `yq` / `jq` extraction exercise (Ch 14), preceded by a brief `jq`/`yq` intro in Ch 14 Concepts and a `jq`/`yq` availability check in `actionspath doctor`.

Each exercise must:
- (a) reject an unrelated successful command,
- (b) pass with at least two equivalent correct commands.

**Acceptance:** Tests prove (a) and (b) for every practice. No practice can be satisfied by an `echo` placeholder.

---

### P2.3 — Numeric primitive (machine-verifiable)
Single-integer answers only. Subtypes:
- **Matrix job count:** `{os: [u, m], java: [17,21], exclude: [{os:m, java:17}]}` -> `3`
- **Critical path:** three jobs with `needs`; minimum wall-clock
- **Cost estimate:** `runner minutes x multiplier x rate`
- **Retry waves:** `max-parallel: 2`, `7` jobs -> waves

**Author:** ~10 questions across Chapters 2, 7, 10, 15, 17.
**Acceptance:** Each question has a stated verification (docs URL, `act` run, or repo run) in its `verify_note`. Single-integer grading; cannot be gamed by structure.

---

### P2.4 — `act`-executed Labs 2 and 6 (machine-verifiable)
Close the review's "every scenario is static YAML" finding by executing two boss labs end-to-end.
- **Lab 2 (disk reclaim):**
  - The workflow runs under `act`.
  - Pass requires the disk-reclaim step to execute AND the matrix/cache steps to be present in the run.
- **Lab 6 (canary rollback):**
  - A toy traffic-switch script runs in-job.
  - A scripted failure injection MUST trigger the rollback step.
  - The workflow's exit code must reflect the failure.

**Acceptance:** A workflow that contains the right YAML but does not execute correctly fails the badge.

---

### P2.5 — Red-team + verification-note discipline (process + CI lint)
Two conventions, enforced by CI:
1. **Verification notes:** Every exercise with `mechanism: mc | reflect` (or any behavioral claim) must include a `verify_note` citing GitHub docs, an `act` run, or a repo run. No note -> no merge.
2. **Red-team pass:** A second agent runs against every new exercise and attempts:
   - (a) a wrong solution that passes,
   - (b) a right solution that fails.
   Any finding blocks merge.

**Hotspot checklist — embedded in lint.** Questions touching any of these require a `verify_note`:
- `pull_request_target`: "It checks out the PR head" — actually checks out base by default
- `fail-fast: false`: "Prevents queued jobs from being cancelled" — only stops running jobs cancelling each other
- `needs` + `if: always()`: "Always runs" — actually runs only if the dependency job started
- Permission defaults: "Default is write-all" — read-only for repos after ~2023
- `GITHUB_ENV` timing: "Available in the same step" — available in the next step
- Matrix `exclude` + `include`: "Exclude can remove include-added entries" — it cannot
- YAML `on:`: "It's the string on" — YAML 1.1 parses bare `on` as boolean `True` (Norway problem)
- `workflow_run` context: "Runs with the trigger's permissions" — runs in default branch context
- `hashFiles`: "Relative to repo root" — relative to `GITHUB_WORKSPACE`
- Required status check: "Match the workflow name" — matches the job name, including matrix expansion
- Composite action `if:`: "Action-level conditions exist" — only per-step
- `concurrency`: "Re-evaluated mid-run" — evaluated at trigger time

**Acceptance:** A deliberately-wrong semantic claim fails lint.

---

### P2.6 — Ground and persist AI answers (P1, human-reviewed)
**Problem:** In a live session, the AI answer to "what is a runner" answered generically and truncated mid-word; the answer vanished when the learner pressed Enter; "what is lint" named no tools; "what is workflow_dispatch" was a one-line definition, not a lesson. The AI has no chapter context, no output budget guarantee, and no persistence. Every answer is lost the moment the learner advances — the highest-friction UX defect in the tutor.

**Do:**
- **Persistence:** Append every Q/A to `~/.actionspath/ai_log.md` with timestamp, `chapter_id`, model, and word count. Add `actionspath ai-log [--tail N]`.
- **Pager, not panel:** Render with `rich.markdown.Markdown` inside `console.pager(styles=True)`. Remove `Panel` wrapping. `q` exits; terminal restores cleanly (composes with P2.0).
- **Truncation detection:** Raise `max_output_tokens` to `2048` (Gemini). If `candidates_token_count >= max_output_tokens - 10`, append `"(answer may be truncated — ask a narrower question)"` and log a warning.
- **Context packet:** Send to the model: `chapter_id`, `chapter_title`, `concept_text`, `module`, `learner_level` (`"engineer; fluent in Git, Linux, Docker; new to GitHub Actions"`), `curriculum_index` (all 31 titles + one-line objectives), and a short glossary. Document the packet shape in `actionspath/data/schema.md`.
- **System prompt (verbatim):**
  ```text
  You are a tutor inside ActionsPath, a hands-on GitHub Actions course.
  Rules:
  Answer using THIS COURSE's vocabulary and chapter ordering. When a
  concept is covered in a chapter, name it: "see Chapter 6 — Runner
  Architecture".
  Be specific: for tooling, name real tools (ESLint, Ruff, Pylint,
  SonarQube, CodeQL, actionlint). For terms, give a one-sentence
  definition followed by one concrete example from a workflow.
  Never invent GitHub Actions behavior. If unsure, say so and cite
  https://docs.github.com/actions.
  Keep the answer under 200 words unless the learner asks for depth.
  End with one "try this next" pointer to a chapter or exercise.
  Do NOT reveal the full solution to a broken scenario the learner has
  not attempted yet.
  ```
- **Citation footer:** Show chapter context, model name, word count. Offer `[y/n] Was this helpful?` saving locally to `~/.actionspath/ai_feedback.jsonl` (opt-in, no network).
- **Hint gating (composes with M5):** Full solutions to current broken scenarios are gated behind a `[h]int` escalation: first a nudge, then a diagnosis, then the fix. Do not expose the fix on first ask.

**Acceptance:** A 400-word answer renders fully, scrolls in `less`, and survives `q` with the terminal intact (tested via `stty -a` diff, reused from P2.0). Answers persist and are retrievable via `actionspath ai-log --tail 1`. "What is a runner" mentions hosted vs. self-hosted and cites Chapter 6, under 200 words. "What is lint" names at least two real tools. Truncation warning fires in tests (mock a short `max_output_tokens`). Asking for a fix on an un-attempted scenario returns a hint, not the solution.

**Why P1:** This is the only learner-facing feature that consumes tokens, disappears, and can teach wrong content in one interaction. It is higher priority than P2.2 because it affects every chapter.

---

### P3 — Semantic content (gated, human review)
Starts only after P2.5 is operational.
- Add:
  - Predict-the-outcome questions across ~15 chapters.
  - Find-the-line (diagnosis before fixing) across ~5 chapters.
  - Debug-from-log across ~3–5 chapters.
- **Workflow:** Agent drafts -> red-team agent verifies -> human reviews against the hotspot table.
- This is the only milestone where human time is the rate limit. Accept it. Budget for it.

---

### P4 — Full-stack domain anchoring (mechanical, low risk)
Rotate ecosystems across the existing chapters — not Java-only, not Node-only.
- **Ch 10 (caching):** `~/.m2` + `pom.xml` AND `~/.npm` + `package-lock.json` AND `~/.composer` + `composer.lock` — one chapter, three examples, same concept.
- **Ch 7 (matrix):** Node 18/20/22 x PHP 8.2/8.3 x Java 17/21 — pick one axis per exercise, rotate.
- **Ch 13 (publishing):** `ghcr.io` with `eclipse-temurin:21-jre`, `node:20-alpine`, `php:8.3-fpm`.
- **Ch 19–20 (security):** Semgrep + Snyk + CodeQL across Java/JS/PHP; CycloneDX SBOM; Trivy for images.

**Acceptance:** No chapter is stack-monocultural; each concept appears in at least two ecosystems.

---

## DELIVERY ORDER
1. **P2.0** — terminal fix. Start immediately; it's daily friction.
2. **P2.1** — schema generalization. Can run in parallel with P2.0.
3. **P2.2 + P2.3** — command + numeric. Parallelizable; both self-verifying.
4. **P2.4** — `act` labs. One agent, one weekend.
5. **P2.5** — red-team + notes. Must land before P3.
6. **P2.6** — AI grounding. Independent of P2.1–P2.5; can slot in anytime after P2.0.
7. **P3** — semantic content. Gated.
8. **P4** — domain anchoring. Anytime after P2.1; lowest risk.

## VERIFICATION DISCIPLINE (the core rule)
After each milestone, report three counts:
- **Machine-verified:** pass/fail is mechanical (exit code, output, execution)
- **Semantically-verified:** pass/fail is a cited claim (`verify_note` present)
- **Unverified:** neither

Target at merge: `unverified = 0`. If `unverified > 0`, the milestone is not done.

## WHOLE-PLAN ACCEPTANCE
- Full test suite passes with and without `actionlint` and `act` installed.
- Every exercise in the repository declares a `mechanism`.
- Every exercise with `mechanism: mc | reflect` (or any behavioral claim) has a `verify_note`.
- Labs 2 and 6 fail a workflow that merely contains the correct YAML.
- No chapter is stack-monocultural after P4.
- A learner can distinguish, from the UI, "I wrote the right YAML" from "I demonstrated the behavior."
- Arrow keys and history work at every prompt; history persists across restarts.
- Every AI answer persists to `~/.actionspath/ai_log.md`, renders with markdown, paginates, and cites chapter context.

## REPORTING FORMAT FOR EACH MILESTONE
Every merged milestone reports:
- Milestone ID + commit range
- What changed (files, schema, content count)
- Verification report: machine-verified / semantically-verified / unverified
- Tests added proving (a) wrong-solution-rejected and (b) equivalent-solution-accepted
- What remains unverified and why (if any)
- Hotspots touched with their citations

*Work milestone by milestone. Do not batch. Report after each.*
