# ActionsPath chapter Recall plan

Status: first usable slice implemented in source. Chapters 1–10 have authored recall sections; other chapters use their objectives and quiz items until reviewed. Verification: all 31 chapters load, Chapter 3's card opens, an isolated interactive run saved three answers, and 122 focused tests passed. Learner progress was not used for these checks.

This chapter Recall is separate from the existing `actionspath recall 1` through `6` workflow-from-memory exercises. It never moves a chapter cursor, deploys a scenario, or awards course XP.

## Learner flow

- `actionspath chapter-recall` asks up to eight due questions from chapters already reached.
- `actionspath chapter-recall 3 --card` shows a read-only reference card; Browse accepts `card 3`.
- `actionspath chapter-recall 3` practices Chapter 3; Browse accepts `k 3`.
- `actionspath chapter-recall --exam` runs a short optional cumulative check, one question per reached chapter where possible. `actionspath chapter-recall 3 --exam` checks up to five items from that chapter.
- After a gap of two or more local calendar days, the interactive launch offers a three-question warm-up, cumulative check, or immediate continuation once that day.
- The main menu has `k` for due chapter questions. Module-level build-from-memory recall retains its existing command and progress key.

## Content and progress

An optional `recall` section in each chapter YAML holds `takeaways`, `commands`, `traps`, and stable-ID `questions`. There is no fixed number of takeaways: authors include what that chapter needs. New scored questions use the existing deterministic quiz formats and must include an explanation. Until each chapter receives an authored card, objectives and supported quiz questions provide a fallback.

Answered items are stored under `chapter_recall` in the existing progress file. Each item has a last attempt, result, success and lapse counts, interval, and next due local date. Correct practice answers move through 1, 3, 7, 14, and 30 day intervals; misses return the next day. A correct multiple-choice answer in a checkpoint does not advance the recall schedule. Reading a card and leaving before answering do not change item schedules.

## Work remaining

- [ ] Author and review cards across all 31 chapters, prioritizing explanations, workflow writing, log diagnosis, and common mistakes. Avoid duplicate quiz wording where possible.
- [ ] Add due counts to the menu and Browse (stats already has one), and a chapter chooser that requires no typed number.
- [ ] Improve cumulative exam selection to mix old and recent topics and show topic-specific follow-up links.
- [ ] Add self-rated explanation prompts for understanding that deterministic checks cannot grade well. Keep them separate from scored exam results.
- [ ] Audit every direct learning command for the same streak rule; opening the app and reading a card alone must not count.
- [ ] Add optional AI explanations only after the offline authored answer path is dependable. AI must not be the sole scorer or receive secrets or full progress files.
- [x] Exercise the authored chapter in isolated progress and run focused CLI, progress, content, and integration checks.
