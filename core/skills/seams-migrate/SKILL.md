---
name: seams-migrate
description: Migrate exactly one slice of an existing application into a gated seams module, following an approved migration plan. Pins current behavior with characterization tests first, then extracts the domain, the use case and the interfaces, moves I/O into adapters wired in the composition root, brings the slice under the gates, and ends with one reviewable commit or pull request. Use when the user asks to migrate, refactor or move part of a brownfield app into seams, or to do the next slice of the migration plan.
---

# Migrate

**Purpose:** move one slice of legacy code into a seams module, and keep its behavior.
**Input:** the approved `docs/seams/migration-plan.md` and the slice to migrate (the next planned one unless the human names another).
**Output:** one module slice under every gate, callers redirected, the plan updated, one commit or pull request.
**Done when:** the gates command is green, the characterization tests are green, and the human approves the change.
**Never:** change behavior that the human didn't approve; migrate a slice that is not in the approved plan; migrate more than one slice per run; loosen a gate or a threshold; fix a bug found on the way without asking (record it in the plan).

Read first: `AGENTS.md`, `docs/seams/migration.md`, `docs/seams/architecture.md`, `docs/seams/testing.md`, the reference module if one exists.

## Before you start

- Confirm the plan's status is approved and the slice is listed. If there is no approved plan, stop and use `seams-assess`.
- Mark the slice **in progress** in the plan.
- State the focused task: the slice, its module, the entry points to pin, the files that will move, the callers to redirect, the allowed edit scope. Anything outside it is reported, not changed.
- Work on a branch named after the slice.

## Steps

1. **Pin current behavior.** Write characterization tests at the entry points the plan lists, through the code as it is today, and at a border that the move won't touch. Assert observable results: responses, stored data, calls to external services, errors. Freeze the clock and seed randomness. Run them against the unchanged code: they must pass. If one cannot pass without changing code, the behavior is not what you thought; record it and adjust the test to what the code really does. Check coverage on the code that will move and add tests until every path that moves is pinned. Name the files `*.characterization.test.<ext>`, so that the mutation gate leaves them out. Commit: `test(<module>): pin current behavior of <slice>`.
2. **Specify what is.** Draft the feature file for the use case from the characterization tests: rules and scenarios that describe current behavior, in domain terms. Draft the contract suite of each need and the list of each inbound adapter the same way. Show the spec to the human for approval, under its five headings, and commit it on its own, as in `seams-specify`. It describes what the code does today, even where that looks wrong; open questions go in the plan. If a small change of behavior belongs with this slice, propose it here, as a list apart from what stays the same. Once approved, the spec says the new behavior from the start, and those scenarios stay red until step 9 makes the change.
3. **Create the module** with the tree in `docs/seams/architecture.md`, where the stack profile says modules live. Leave out a folder until it has a file. A new folder is under every gate from its first file. If the module reuses a legacy folder, take the folder out of `notModules` and of every other list of legacy folders in the stack configs.
4. **Extract the domain.** Move the business rules found in the slice into `domain/`, as pure code that imports nothing. Write domain tests named after each rule, red first: the tests fail until the rule exists in the domain, then pass.
5. **Define the interfaces.** The inbound interface for the use case, in domain vocabulary. One outbound interface, with its approved contract suite, for each provider, table or piece of legacy code the slice still needs.
6. **Write the use case** implementing the inbound interface. It puts the steps in order; the domain decides.
7. **Move I/O into adapters.** The definition of each table the module owns moves with it, to its own table file. Each outbound interface gets an adapter: the real one, wrapping the existing database, API or legacy code (a temporary seam if it calls legacy code), and a fake only if `fakeable.json` allows it (propose it; the human approves it). Both run the contract suite.
8. **Wire it.** Step definitions call the inbound interface; the test wiring connects fakes (fast) and real adapters (full, never wrapped). The application's composition root connects the real adapters for production.
9. **Redirect callers.** Write the inbound adapter in the module, with its test. The old entry point becomes one line that forwards to it. Redirect any other callers the plan lists. Run the characterization tests after each redirect: they must stay green without being edited. **Then make the changes that the human approved,** in a commit of their own: see exactly the tests they were meant to break fail, and edit only those.
10. **Delete what nothing calls.** Remove the old implementation once no caller is left. Remove characterization tests that duplicate scenarios now proven through the inbound interface; keep the ones that still protect how requests arrive, as inbound adapter tests. A test that stays for good gets an ordinary name; one that still depends on old code keeps the temporary one. Say which and why in the commit message.
11. **Bring the slice under the gates.** Run the gates command. The module must pass every gate the rest of the modules pass. Add the slice's paths to anything the gates need (conventions, CODEOWNERS). Tighten a legacy threshold if the slice allows it; never loosen one.
12. **Review.** Run `seams-review` on the slice's diff and handle its findings, both as the "Review and end" section of `seams-refine` says. If a fix would change behavior, keep the behavior: note it in the plan, and under "Decisions" in the pull request. After three attempts at the same red gate, stop and bring the last failure, what you tried and your best guess.
13. **Update the plan and the findings log.** Mark the slice **done**, add a log row (date, commit or PR, notes), record any bug or question found. Append to `docs/seams/FINDINGS.md` what this slice found and what caught it (a characterization test, a gate, the review), and mark the findings it fixed with a link to the change.
14. **Deliver.** One pull request (or one series of commits on the slice branch) whose description lists: what moved, what was created, which behavior changed, which callers changed, which characterization tests were removed and why, and anything recorded in the plan. Open it as a draft. When the checks are green, mark it ready for review only with the ready command of `AGENTS.md`, which puts the architecture map in the description first. Then handle the automated review, if there is one, as the "Review and end" section of `seams-refine` says. After the merge, end the session with the closing block of `docs/seams/workflow.md`: next is the next slice of the plan, in a new session.

## Cross-cutting slices

Some planned slices create no module: a rename across the codebase, a schema or contract change the design needs, a formatter applied for the first time. For those, skip steps 2 to 10; updating consumers (clients, evals) is part of the mechanical change. Pin behavior first (step 1, often a before/after golden run of an existing end-to-end or eval harness), make the change mechanically, keep the pinned behavior identical apart from the planned change, and still run the gates, review, update the plan and deliver one reviewable change. A schema or contract change ships with its data migration and the updates to every consumer (clients, evals) in the same change, marked for human review.

## Hard rules

- Characterization tests are never edited to make refactored code pass. If one breaks during the move, the refactor changed behavior: undo or fix the refactor. Only an approved change of behavior, in its own commit, edits them.
- The migrated module imports no legacy code. Legacy code it still needs sits behind an outbound interface.
- Legacy code calls the module only through its index file.
- If the slice turns out bigger than planned or touches something the plan did not foresee (shared tables, auth, data migration), stop, report, and propose splitting the slice in the plan.
