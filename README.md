# ActionsPath

**Learn CI/CD and GitHub Actions in your terminal.**

ActionsPath combines short explanations, decision and local command practice, editable workflow scenarios, quizzes, six end-of-module boss labs, and six optional build-from-memory exercises. The optional Chapter 0 covers Git, pull requests, exit codes, and YAML before the GitHub Actions course.

## Learning flow

Each chapter follows **concepts → practice → scenarios → quiz**. Practice asks you to make a workflow decision; optional Chapter 0 also teaches local commands. Quizzes begin with recall, then application, then required transfer questions. You can ask for hints, skip an item, and return later. Skipping a scenario requires confirmation, and `actionspath scenarios <num>` reopens skipped scenarios for another try. Chapter and lab workspaces preserve edits so you can resume. A skipped or failed section does not count as mastery.

- **Finished** means you reached the end of a chapter.
- **Mastered** means you passed its practice, scenarios, and quiz.
- **Boss lab badge** means the lab's local checks passed. It is a learning badge, not a professional certification.
- **Build from memory** is an optional exercise after each module. Start with a blank workflow, write a short explanation, check the local objectives, then compare your explanation with a rubric. It does not affect chapter completion or points.

Missed quiz questions enter a review queue for later recall. Build-from-memory exercises also schedule a later retry: one day after a missed objective or idea, three days after a pass, and seven days after a second consecutive pass. They show the specific objectives or explanation points you marked weak. A scheduled retry after a pass starts from blank files; the previous solution is archived in that exercise's workspace. Quizzes include multiple-choice, true/false, fill-YAML, dependency prediction, and synthetic-log diagnosis questions with explanations. Chapters 2 and 3 now have ten questions each, progressing from Foundation to Application to Transfer; the later diagnosis items ask for a cause, supporting evidence, and repair. The progress screen distinguishes chapter completion, mastery, lab badges, and review due.

## Install and start

```bash
uv tool install https://github.com/mohssine0e/actionspath/releases/download/v0.3.11/actionspath-0.3.11-py3-none-any.whl
actionspath doctor
actionspath start 0
```

To run from a clone:

```bash
git clone https://github.com/mohssine0e/actionspath.git
cd actionspath
uv sync
uv run actionspath
```

Chapter 0 is optional. Run `actionspath start 1` to begin the core course.
For a later release, install its wheel URL with `uv tool install --force`.
Progress stays in `~/.actionspath` when the tool is updated.

To retry a skipped scenario, open `actionspath`, choose **Browse chapters**, then enter
`r 2` for Chapter 2 (or `r <chapter>` for another chapter). Choose a listed
scenario. Solving or leaving it returns to the retry list, and `q` returns to
the chapter browser. This does not advance the lesson or award XP.
If no skips were tracked, the same menu lets you replay any scenario.

## Commands

| Command | Purpose |
| --- | --- |
| `actionspath` | Open the interactive menu |
| `actionspath start <num>` | Start a chapter (0–30) |
| `actionspath practice <num>` | Open practice |
| `actionspath scenarios <num>` | Open editable scenarios |
| `actionspath lab <module>` | Open a boss lab (1–6) |
| `actionspath recall <module>` | Write a workflow and explanation from memory (1–6) |
| `actionspath recall due` | Revisit scheduled build-from-memory exercises |
| `actionspath review` | Recall due questions from earlier mistakes |
| `actionspath stats` | Show finished and mastered chapters, badges, and due review |
| `actionspath list` | List chapters and labs |
| `actionspath doctor` | Inspect local tools |
| `actionspath config --set-key` | Set an optional Gemini API key for hints |
| `actionspath reset --all` | Reset local progress |

## What validation proves

Scenario, lab, and recall checks parse YAML, inspect workflow structure and job dependencies, evaluate task assertions, and use `actionlint` when it is installed. These checks do **not** execute a workflow on GitHub or prove a deployment is safe. Recall explanations use a self-check rubric; the app does not automatically grade prose. Recall files are saved under `~/.actionspath/recall/` so you can resume. Practice commands run locally with your user permissions; their working directory is not a sandbox.

Chapter 0 command practice accepts the shown command or supported simple alternatives. Decision practice grades a choice without running it as a command. The scenario prompt accepts local inspection commands; edit workflow files through the editor control. Command and scenario restrictions reduce accidental command execution but do not isolate processes from your account.

Progress is stored in `~/.actionspath/progress.json`. See the [course content schema](actionspath/data/schema.md), [quality improvement plan](.plans/QUALITY_IMPROVEMENT_PLAN.md), and [V2 master plan](ACTIONSPATH_V2_MASTER_PLAN.md). Course authors can run `python -m actionspath.content.quality`.

## License

Apache-2.0. See [LICENSE](LICENSE).
