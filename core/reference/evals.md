# Evals

Only for an application where an AI model answers a need.

A contract suite proves that an AI model's answer has the right form, and that each failure is handled. It can't prove that the answer is right: the model can be wrong, and it can answer differently each time. **An eval measures how often it is right.** It is a test suite, not a module.

- **Every need that an AI model answers has an eval,** in `evals/<module>/<need>/`, built in the same pull request as its real adapter. When the answer also depends on what the use case looks up, the eval calls the use case.
- **The human approves the cases and the goal first,** with the spec. Start with 20 to 50 cases, each with its expected answer, taken from real failures when there are any. Include cases where the right answer is not to answer. The agent never changes a case or a goal, or copies a case into the prompt, to get a better result.
- **A dangerous mistake has its own number and its own goal,** so a good average can't hide it. It counts even if it happens in only one run.
- **It runs the real adapter, several times for each case.**
- **Code checks the answer whenever it can.** Another model judges only what code can't, and a person compares a sample of its verdicts with their own.
- **It runs again when the prompt, the model or its settings change,** with one command. The pull request shows the result against the goal, before and after.

An eval is a report, not a gate: it costs money, and the same code can get a different result. When it misses the goal, that goes first under "Decisions" in the pull request, and the human decides if it can merge. The conventions gate only checks that the eval exists: each entry of `fakeable.json` says in `aiModel` if an AI model answers the need, and if it is `true`, `evals/<module>/<need>/` can't be empty.
