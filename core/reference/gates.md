# Gates

A written rule is an instruction; a gate is a measurement. An agent follows an instruction most of the time; a gate checks one property the same way every time. **A gate blocks a change until its rule holds.** A report only informs.

This file says what each gate checks, in any stack. The stack profile names the tool and its configuration.

## The ten gates

| Gate | The question it answers | Blocks on |
|---|---|---|
| Types | Do the parts fit together? | Any type error, under the strictest practical settings |
| Lint and format | Is it one style, with no escapes? | A broken rule or format: a disable comment without a reason, a module replaced by a mocking library, a class that extends anything but an error |
| Architecture | Does every import point the allowed way? | An import that `architecture.md` doesn't allow, or a cycle, between files or between modules; in the domain, the interfaces and the use cases, also a built-in that reaches outside, which needs no import. It can't see what a query does |
| Conventions | Is every set of four files complete? | A missing file or test, a file outside the tree, a fake that isn't in `fakeable.json`, a need that an AI model answers without an eval, a journey without its end-to-end test |
| Domain and adapter tests | Does each part work on its own? | A failing test, a test that didn't run, or a contract suite that fails on the fake |
| Use case tests | Does the module do what the spec says? | A step that fails or is missing, or a scenario that didn't run, with the fast wiring |
| Full wiring | Does it still hold with the real adapters? | A failing scenario or contract suite, against the real providers |
| End-to-end | Do the critical journeys work for a user? | A failing journey |
| Mutation | Would the tests notice a broken rule? | More than 20% of the broken versions still pass, in `domain/` and `use-cases/` |
| Protected files | Did the owner approve changes to the rules? | A protected file changed without approval |

Full wiring and end-to-end may retry once, because real services flake. A second failure is real.

**Every test runs.** A test that didn't run proves nothing, and the result still looks green. The only test that may wait is the one of a real outbound adapter, because it calls a real service: it runs in the merge lane. Check what ran, not how the test was written, so that no way to skip gets through.

## When each gate runs

Run each gate at the earliest moment it is fast enough for.

| Moment | What runs | Where |
|---|---|---|
| On save | Types and lint, on the file | Your machine |
| Pre-commit | Types, lint on the changed files, architecture, conventions | Your machine |
| Pre-push | The fast lane: the first six gates, also called the gates command | Your machine |
| CI server, on every push | The fast lane again | Server, required |
| Before merge, once the pull request is ready for review | The merge lane: full wiring, end-to-end, mutation on the modules that changed. The owner approves protected files | Server, required |
| Nightly | Mutation on all the code | Server, only reports |

An approved spec is committed on its own, before its code. So the pre-commit hook runs the conventions gate with `--allow-unbuilt-specs`, which accepts a feature file or a contract suite whose set nobody has started. The gates command doesn't: a spec without its code can be committed, but not pushed or merged.

Anyone can skip a check on their own machine, so the server repeats it. The merge lane is slow, so a draft skips it. It starts when the pull request is marked ready for review, runs again on every push after that, and has to pass before the human approves.

## Required or optional

Every gate is required, with three exceptions:

- **Mutation:** a project may opt out in its setup decisions, with the reason written down.
- **Full wiring:** required once a module has a real outbound adapter.
- **End-to-end:** required once the app has a UI. Until then the list of journeys is empty.

## Protected files

A gate an agent can edit is not a gate. CODEOWNERS requires the owner's approval for:

- Specs: `**/*.feature` and `**/*.contract.*`
- End-to-end tests: `tests/e2e/`
- The evals, with their cases and goals: `evals/`
- The composition roots for tests: `**/features/support/`
- The two lists: `fakeable.json` and `journeys.yml`
- `scripts/gates/`, every tool configuration and `.github/workflows/`
- `AGENTS.md`, `CLAUDE.md`, the skills and `docs/seams/`

Branch protection on the main branch makes it binding: a pull request and green checks required, code-owner review, no force push and no way around it for admins.

**It takes two identities.** If the agent works under the human's account, GitHub can't tell them apart, and never counts an author as the approver. Give the agent its own account or GitHub App, without admin rights.

**When it can't be enforced** (one shared identity, or a private repository on a free plan), keep CODEOWNERS as the written list and add a rule to `AGENTS.md`: the agent never merges a pull request that touches a protected path, unless the human says to merge that one and its checks are green. Record it as a known risk.

## How an agent cheats, and what stops it

| How | What stops it |
|---|---|
| Change the rule: delete a scenario, lower a threshold, exclude files | Protected files |
| Approve its own change | Separate identities |
| Escape the check: an untyped value, a rule disabled inline | Lint |
| Turn off a test: skip it, or expect it to fail | The test gates: every test runs |
| Reach outside without an import: a built-in network call | Architecture |
| Test nothing: a deleted test, a step without assertions | Mutation |
| Hide the code: a shared folder that imports everything | Architecture |

## Say what is allowed

**Write every rule as a list of what may pass, and let everything else fail,** when the tool offers such a list; don't build one by hand. A list of what is forbidden lets through the case nobody thought of, and nothing tells you.

- **A new rule, or a change to one:** try something it should stop and something it should accept. Then ask what it misses, and use the questions below to decide if that matters.
- **Some tools can only forbid,** as most lint rules do. Check the result instead when you can: which tests ran, not every way to skip one. If you can't, forbid the common cases and stop.
- **An exception is one more line in a protected list,** with its reason, so the human sees it.

## When to add a check

A gate catches what an agent does by accident. It can't stop every trick, and each patch costs more and catches less. Add a check only when all three are true:

1. **The mistake is likely, and nothing else would notice it.** It has happened, or an agent doing good work would easily make it.
2. **One simple check covers it,** with a standard tool or a short script, and it doesn't grow with every new case.
3. **The rule makes sense in any stack,** even if each stack checks it with another tool.

If one is missing, write the rule in one sentence and leave it to the review. When a check needs a second patch, stop and do the same. A stack whose tools can't check a rule easily says so in its README. The pull request that adds or widens a check answers the three questions.

## Policies, not scores

When a measure becomes a target, it stops measuring. Block on a policy, such as "the tests can fail", not on a number that an agent can raise without proving anything. Coverage and complexity are signals for the reviewer.

## Three decisions stay human

Each lives in a protected file, and a gate checks the code against it on every change:

1. Approving each spec.
2. Choosing the critical journeys: `journeys.yml`.
3. Owning the list of what may be faked: `fakeable.json`.
