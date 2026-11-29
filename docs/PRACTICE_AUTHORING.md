# Decision practice authoring

The practice stage uses a short situation and a choice before the learner edits a workflow in scenarios. It should test the chapter's main decision, not recall a keyword already asked in the quiz. Chapter 0 keeps local command setup practice.

## Content contract

```yaml
command_practice:
- id: cmd-01
  kind: decision
  title: Predict dependency outcomes
  instructions: >-
    Build failed; test needs build; lint is independent. What is the expected next state?
  hint: Follow each dependency edge separately.
  validation:
    type: decision
    options:
    - Test skips while lint can continue
    - Both test and lint must skip
    - Test runs because it has needs
    correct: Test skips while lint can continue
    explanation: >-
      A failed prerequisite blocks its dependent job by default; independent jobs are unaffected.
  points: 10
```

- Keep the old `id` and point value when replacing a command so saved section progress remains compatible.
- Write a concrete workflow situation. The correct choice must be unambiguous; the other choices should reflect likely mistakes.
- Give a clue that directs attention to evidence without naming the answer. Explain the rule after success.
- Use two to four unique, nonempty options. `correct` must match one option exactly. Answer letters are A–D.
- Decision answers are graded as text choices and never executed as commands. Existing scenario editing remains the hands-on follow-up.
- A correct first attempt without a clue earns points. A retry or revealed solution can complete practice but does not earn those points; the later quiz still checks mastery.

Run `python -m actionspath.content.quality` and the acceptance tests after authoring. The automated checks verify the schema and keyed answers; a learner trial is still needed to judge challenge and clarity.
