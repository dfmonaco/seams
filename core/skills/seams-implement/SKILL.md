---
name: seams-implement
description: Implement an approved spec test-first in a seams project, producing the missing files of each set of four (steps, inbound interface and use case; adapters and their tests), domain tests and listed fakes. Use after a spec has been approved and the user asks to implement, build or make it work.
---

# Implement

**Purpose:** make it work.
**Input:** the approved feature file (or list of behaviors, for a technical piece), the contract suites and the list of each inbound adapter, and a module to imitate.
**Output:** the missing files of each set of four, the domain with its tests, and fakes only from the list.
**Done when:** scenarios, contract suites and domain tests pass.
**Never:** edit the spec, fake anything inside the module, or write code before seeing a test fail for the expected reason.

Read first: `AGENTS.md`, `docs/seams/architecture.md`, `docs/seams/testing.md`, and the reference module that `AGENTS.md` names (or the most complete module).

## Before you start

- Go to the branch that has the spec's commit, and read that commit, its message too. If there is no approved spec, stop and use `seams-specify`.
- State the focused task: target module, its interfaces, files to follow, allowed edit scope, approved spec, gates command. Anything outside the scope is reported, not changed.
- For each need, check whether `fakeable.json` allows a fake. If the tests need one that isn't listed, stop and ask.

## Order of work

From the spec inward, always red before green. File names come from `docs/seams/architecture.md`.

A technical piece with a list of behaviors has no feature file, so it skips steps 1 to 4. Write one ordinary test for each behavior, with its sentence as the name, see it fail, then write the code. The rest applies as it is, where the piece has such a part.

1. **Steps.** Write `features/steps/<use-case>.steps.<ext>`. Each step calls the inbound interface and nothing else. Run the scenarios: they fail because the interface doesn't exist. That is the expected red.
2. **Inbound interface.** Write `interfaces/inbound/<use-case>-interface.<ext>` in the module's words. State behavior, not only types: units, repeats, and every way it can end.
3. **Use case.** Write `use-cases/<use-case>.<ext>`: the steps, in order. The domain decides.
4. **Domain.** For each `Rule:`, write domain tests named after its sentence, see them fail, then write the rule in `domain/`, by concept (`order.<ext>`), not by use case.
5. **Outbound adapters.** For each new need, write the real adapter (`adapters/outbound/<technology>-<need>.<ext>`) and its test, which runs the contract suite. Write the fake the same way, if it is listed. A table the module owns gets its definition in `<name>-table.<ext>`; reading another module's table follows the Data section of `docs/seams/architecture.md`. A call over a network has a time limit, and a lost answer is a result of its own. A test that makes real calls waits longer than the limits of all its calls together, so a slow provider fails as the adapter's result and not as the test's. If an AI model answers the need, read `docs/seams/evals.md`, write the script that runs its approved eval, run it, and improve the prompt, never the cases.
6. **Inbound adapter.** For each one in the spec, write `adapters/inbound/<channel>-<use-case>.<ext>` and its test: a real request, a fake use case. Each sentence of its approved list is the name of a test: see it fail first. The list is in the message of the spec's commit. Refuse input it can't read. If an inbound adapter has no approved list, stop and use `seams-specify`.
7. **Wire it.** Test composition root: fast wiring with fakes for external services only, full wiring with real adapters only, never wrapped. Then the application's composition root. A framework's entry point gets one line that forwards to the inbound adapter.
8. **Green.** Make the smallest change that passes each test, until all pass.

## Rules while implementing

- If a test fails for another reason than the expected one (an import, a typo), fix that first and see the real red.
- If the spec can't be implemented as written, stop. Bring the scenario or contract test, why it looks wrong, and a rewrite to approve.
- If the spec doesn't cover a case, don't ask. Decide it as `docs/seams/workflow.md` says ("Stop and ask"), and note it for the pull request.
- **After three attempts at the same failing test or gate, stop.** Bring the last failure, what you tried, and your best guess at the cause.
- Imitate the reference module's structure, names and error handling. A pattern it doesn't show is a decision to note.

## Write the least code

The architecture decides which boundaries exist; this list decides how little code fills them. If nothing requires the code, write none. Otherwise take the first of 2 to 6 that does the job.

1. **Does it need to exist?** A scenario, a `Rule:`, a contract suite or an approved behavior must require it.
2. **Is it already in the codebase?** Reuse the concept that owns it; another module only through an adapter and its index file.
3. **Does the standard library do it?**
4. **Does a dependency the project already has do it,** or a library or service that `docs/seams/foundations.md` names? Use it only inside an adapter.
5. **Can it be one plain expression?** Only if it stays readable.
6. **Only then** write the minimum that passes the failing test.

It never removes what seams requires: the sets of four, the wiring, a failing test first, input validation, error handling that prevents lost data, or a security check. It also works the other way: add an interface or a layer only where `docs/seams/architecture.md` asks for one.

## Handoff

When everything is green, go on with `seams-refine` in the same session. If this is the project's first module, name it in `AGENTS.md` as the reference module, in place of the example. Keep for the pull request's description: each decision you made, each eval's result against its goal, anything you deferred, and what you didn't check, such as an adapter that hasn't run against its real provider.
