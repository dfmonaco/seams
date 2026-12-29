# AGENTS.md

This project follows **seams**: maximize agent autonomy within explicit architectural boundaries and objectively verifiable constraints, with engineering effort proportional to risk.

Prompts guide; gates decide. This file holds only what is never negotiable. The skills say how to do each phase; the gates prove that it was done.

## Invariants

1. **The human owns intent.** The human approves the spec before any code and the pull request before it merges. Specs and gate files are protected.
2. **Deterministic gates.** Every change passes the gates command and CI. Nothing merges while a gate is red.
3. **Architecture boundaries.** Imports point toward the rules, and modules connect only through their interfaces.

## Never

- Edit an approved spec: a feature file, a contract suite or the list of an inbound adapter. If it looks wrong, stop and ask.
- Weaken a gate: tool configs, thresholds, `fakeable.json`, `journeys.yml`, contract suites, end-to-end tests, the cases and goals in `evals/`, `scripts/gates/`, CI workflows.
- Change a test expectation to make code pass.
- Fake anything that is not in `fakeable.json`, or anything inside the module under test. The one exception is the use case behind an inbound adapter test.
- Write another module's tables.
- Skip a hook or a check: no `--no-verify`, no skip or only markers, no disable comment without a written reason.

## Always

- One name per set of four: spec, test, interface and implementation (see `docs/seams/specifications.md`).
- Only adapters import another module, and only its index file.
- See a test fail for the expected reason before writing the code that passes it.
- Use the words in `docs/seams/vocabulary.md`, one per concept.
- Run the gates command before saying you are done. (While the `Commands` table still says `TODO`, say which checks you ran instead.)

## Stop and ask

| When | Bring the human |
|---|---|
| The spec looks wrong: it contradicts itself, or can't be built as written | The scenario or contract test, why it looks wrong, and a rewrite to approve |
| The change stops being local: a shared rule, a migration, a security change, another module's inside, anything outside the edit scope | What you would change outside your scope, and why |
| Three attempts, and the same gate is still red | The last failure, what you tried, and your best guess at the cause |

Once the spec is approved, nothing else stops the work. Decide it yourself: the simplest safe option that respects the spec, written down under "Decisions" in the pull request.

## Workflow

```
specify → human approves the spec → implement → refine → verify → review → merge lane → human approves the pull request
```

| Phase | How | Done when |
|---|---|---|
| Specify | skill `seams-specify` | the human approves the spec |
| Implement | skill `seams-implement` | scenarios, contract suites and domain tests pass |
| Refine | skill `seams-refine` | the gates are green, and no test expectation changed |
| Verify | the gates command | every fast gate is green |
| Review | skill `seams-review`, in a fresh context | every finding is fixed, recorded or dismissed (see `docs/seams/workflow.md`, "Is it worth fixing?") |

Scale the workflow to the risk before you start (see `docs/seams/workflow.md`).

A use case takes two sessions: specify, and build (implement, refine, verify and review, which runs in a subagent). End each one with the closing block of `docs/seams/workflow.md`, so the human knows when to stop using it.

A new project starts with a brief: `seams-brief` proposes the modules and the slices to build them in, for the human to approve before the first spec. Then `seams-init` proposes the foundations, what the application is built on: we write what makes it different, and use a library or a service for the rest.

Existing code is migrated, never rewritten: `seams-assess` writes a migration plan for the human to approve, then `seams-migrate` moves one slice per run (see `docs/seams/migration.md`).

## What's next

When the human asks **"What's next?"**, say it in a line or two and stop. When they say **"Continue"**, say it in one line and start. Look at the open pull requests and at every branch, on this machine and on the server: an approved spec waits on a branch that was never pushed. The first row that matches wins:

| What you find | What is next |
|---|---|
| The `Commands` table below still says `TODO` | The next stage in the order that `seams-init` gives |
| A pull request marked ready, with green checks and no open comment | The human's turn: give the link |
| A slice of the migration plan that has been started | Finish that slice, with `seams-migrate` |
| Any other open pull request, or a branch with unfinished code | Finish it: `seams-implement` until the tests pass, then `seams-refine` to the end |
| A branch with an approved spec and no code | Build it with `seams-implement` |
| A migration plan with slices left | The next slice, with `seams-migrate` |
| An approved brief, and no `docs/seams/foundations.md` | The foundations, with stage 2 of `seams-init` |
| A brief with use cases that aren't built | The next use case, with `seams-specify` |
| None of these | Say that everything planned is built, list the foundations still to decide, and ask what they want |

If a branch has uncommitted changes, another session may be working there. Say so, and don't take it over until the human confirms.

## Commands

<!-- Filled in by seams-init from the stack profile. -->

| Purpose | Command |
|---|---|
| Gates (fast lane) | `TODO` |
| Use case tests | `TODO` |
| Domain and adapter tests | `TODO` |
| Mark a pull request ready for review, with its architecture map | `TODO` |

## Reference

- `docs/seams/vocabulary.md`: the words we use
- `docs/seams/architecture.md`: folders, what each may import, names, data, events and calls to the outside
- `docs/seams/specifications.md`: feature files, contract suites, the sets of four
- `docs/seams/testing.md`: one test per part, fakes, wiring
- `docs/seams/evals.md`: only if an AI model answers a need, how to measure its answers
- `docs/seams/gates.md`: what each gate checks, when it runs, what is protected
- `docs/seams/workflow.md`: phases, scaling to risk, focused tasks, parallel work
- `docs/seams/migration.md`: bringing an existing application under seams, one slice at a time
- `docs/seams/stacks.md`: language profiles, framework overlays and the setup questions
- `docs/seams/brief.md`: the approved brief, if this project started with seams
- `docs/seams/foundations.md`: what the application is built on, and what a library or a service does for it, if this project started with seams
- `docs/seams/setup-decisions.md`: the answers to the setup questions, if this project started with seams
- `docs/seams/migration-plan.md`: the approved migration plan, if this project is being migrated
- The reference module, the one to imitate: `TODO` (filled in by `seams-init`). The project's first module takes its place here, in the pull request that adds it
