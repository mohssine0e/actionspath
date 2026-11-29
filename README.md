# ActionsPath

**Learn CI/CD and GitHub Actions in your terminal.**

ActionsPath combines short explanations, local command practice, editable workflow scenarios, quizzes, and six end-of-module boss labs. The optional Chapter 0 covers Git, pull requests, exit codes, and YAML before the GitHub Actions course.

## Learning flow

Each chapter follows **concepts → command practice → scenarios → quiz**. You can ask for hints, skip an item, and return later. Chapter and lab workspaces preserve edits so you can resume. A skipped or failed section does not count as mastery.

- **Finished** means you reached the end of a chapter.
- **Mastered** means you passed its practice, scenarios, and quiz.
- **Boss lab badge** means the lab's local checks passed. It is a learning badge, not a professional certification.

Missed quiz questions enter a review queue for later recall. Quizzes include multiple-choice, true/false, fill-YAML, dependency prediction, and synthetic-log diagnosis questions with explanations. Chapters 2 and 3 now have ten questions each, progressing from Foundation to Application to Transfer; the later diagnosis items ask for a cause, supporting evidence, and repair. The progress screen distinguishes chapter completion, mastery, lab badges, and review due.

## Install and start

```bash
uv tool install git+https://github.com/mohssine0e/actionspath.git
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

## Commands

| Command | Purpose |
| --- | --- |
| `actionspath` | Open the interactive menu |
| `actionspath start <num>` | Start a chapter (0–30) |
| `actionspath practice <num>` | Open command practice |
| `actionspath scenarios <num>` | Open editable scenarios |
| `actionspath lab <module>` | Open a boss lab (1–6) |
| `actionspath review` | Recall due questions from earlier mistakes |
| `actionspath stats` | Show finished and mastered chapters, badges, and due review |
| `actionspath list` | List chapters and labs |
| `actionspath doctor` | Inspect local tools |
| `actionspath config --set-key` | Set an optional Gemini API key for hints |
| `actionspath reset --all` | Reset local progress |

## What validation proves

Scenario and lab checks parse YAML, inspect workflow structure and job dependencies, evaluate task assertions, and use `actionlint` when it is installed. These checks do **not** execute a workflow on GitHub or prove a deployment is safe. Practice commands run locally with your user permissions; their working directory is not a sandbox.

The built-in practice prompt accepts the shown command or supported simple alternatives. The scenario prompt accepts local inspection commands; edit workflow files through the editor control. These restrictions reduce accidental command execution but do not isolate processes from your account.

Progress is stored in `~/.actionspath/progress.json`. See the [course content schema](actionspath/data/schema.md), [quality improvement plan](.plans/QUALITY_IMPROVEMENT_PLAN.md), and [V2 master plan](ACTIONSPATH_V2_MASTER_PLAN.md). Course authors can run `python -m actionspath.content.quality`.

## License

Apache-2.0. See [LICENSE](LICENSE).
