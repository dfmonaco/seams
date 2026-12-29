---
name: seams-assess
description: Read-only assessment of an existing application that maps its entry points, responsibilities, dependencies, side effects and coupling, and writes a migration plan of ordered slices toward the seams architecture for the human to approve. Use when the user wants to adopt seams in an existing (brownfield) codebase, asks to assess, audit or plan a migration, or before running seams-migrate on a project that has no approved plan.
---

# Assess

**Purpose:** understand an existing application and plan its migration to seams in safe, ordered slices.
**Input:** the repository, with the seams agent layer installed, and read access to the seams repository (its `stacks/` profiles and overlays are not installed in the project).
**Output:** `docs/seams/migration-plan.md` at the repository root, filled from `template.md` in this skill's folder, and `docs/seams/FINDINGS.md`, started from `findings-template.md`.
**Done when:** the human approves the plan.
**Never:** change code, configs, tests or dependencies. This skill only reads, runs read-only commands, and writes the plan.

Run it after stage 1 of `seams-init` (the agent layer), so this skill and the reference docs are installed in the project. Read first: `docs/seams/migration.md`, `docs/seams/architecture.md`, `docs/seams/vocabulary.md`, `docs/seams/stacks.md`.

**Read-only commands are allowed:** the existing type check, linter and test suite, dependency graph tools, `git log`. Do not install packages or change config files to run them. If a command needs a service you would have to start (a database, a container), say so instead of starting it.

## Steps

1. **Orient.** Read the README, the project's agent instructions (`AGENTS.md`, `CLAUDE.md`, rules files), package manifests, framework config, folder tree and CI config. Name the stack and pick the language profile and framework overlay by matching the `detect` field of each `stack.json` in the seams repository's `stacks/` (read the README where a layer has no manifest yet). Say how well they fit: full, partial (name what they assume that this project does not, such as a folder layout or several processes) or none. Record the commit you assessed.
2. **Scope.** In a monorepo or a repository with several apps, name the app or package being migrated and what is out of scope. List what this app shares with other consumers (a database schema, an API contract, fixtures, a package used elsewhere): those are **constraints**, and no slice may change them without a separate human decision. Record the project's own coding rules from step 1 that migrated code must keep following.
3. **Entry points.** List every way the application is driven: HTTP routes, server actions, page loads, form handlers, CLI commands, scheduled jobs, queue consumers and worker processes, webhooks. Note every separate process: each one needs its own composition root. Each will forward to an inbound adapter, and is where characterization tests enter.
4. **Follow each entry point inward.** For each one, trace what it calls until it reaches I/O. Separate what you find into:
   - **rules:** what would hold if the business ran on paper: decisions, calculations, validations in business words;
   - **technology:** database, file system, network, external APIs, framework plumbing, UI.
   Note where they are tangled in the same function. That tangle is what migration untangles.
5. **Responsibilities.** Group the rules by what changes together, for the same reason, and name each group in the business's words (not the framework's, like "routes" or "lib"). Where a word changes its meaning, there is a boundary. Each group becomes a candidate module. Note which data each one owns and which data is shared. Flag domain terms that are used for two things, or that differ between code, UI and prompts (for example one word for a customer and for an isolation key): the plan picks one name and asks the human.
6. **Existing seams.** List code that is already behind an interface or already has a test double (a provider interface with a fake, a repository class, a port someone started). Slices reuse them; say what each lacks to meet seams (a contract suite, ownership by one module, an interface with only what it uses).
7. **External dependencies and side effects.** List every dependency the application does not own or cannot run cheaply (APIs, email, payments, AI providers, the clock, randomness), where it is called from, and whether it should be fakeable. These become outbound interfaces and the proposal for `fakeable.json`.
8. **Coupling hot spots.** Shared mutable state, global singletons created at import time, modules everyone imports, tables written from several places, **transactions that write data owned by more than one candidate module**, circular imports, types shared between client and server. Use the stack's tools when available (for example a dependency graph). Use git history (`git log --format= --name-only -- <source paths> | sort | uniq -c | sort -rn`, limited to source code) to see what changes most; on a young repository, or when every file changed only a few times, say that the history gives no signal and order by the other criteria.
9. **Existing tests, harnesses and gates.** What runs today, what it covers, what CI enforces. Run the existing checks (type check, lint, tests) and record the result. Note which stricter settings of the stack profile the legacy code would fail, with examples. Existing tests, end-to-end eval harnesses, fixtures and golden data are assets for characterization. If there is no test runner at all, say so: test tooling then comes from stage 2 of `seams-init` before the first slice.
10. **Target.** Propose the modules, the outbound interfaces each module owns, the framework mapping (where the modules live, which files the framework wants as entry points, and where each composition root goes) when the stack profile does not cover it, which folders stay legacy until migrated, and which gates can run on the whole repository from day one (usually types, lint, format, and architecture rules that only match module paths). A formatter applied for the first time is its own mechanical commit, never part of a slice.
11. **Slices.** Cut the work into slices of one use case or one outbound need each; a rename, a schema or contract change, or a first formatting pass the design needs is its own cross-cutting slice with no module. Order them as `migration.md` says: by who owns the data, then high value and low risk first. Make the first slice that creates a module representative and low risk, because it becomes the reference module for this project; if the stack profile ships a reference module, the first slice must still show how the project's framework maps onto the module tree. Pure rules that are already isolated may be their own small slice or folded into the slice of the use case that uses them; say which. For each slice, fill every field of the template, including which entry points the characterization tests will pin.
12. **Stack and gates, setup decisions.** Fill section 2b: for each gate, the tool from the chosen profile and overlay, its scope, and how legacy code that fails it will be handled (relaxed with counts, baselined, or fixed first); say which gates are not installed and why. Fill section 2c with the standard questions of core and of the chosen manifests, each with its recommended default, and with the discovered questions from this assessment.
13. **Questions, suspected bugs and findings.** Anything that looks wrong goes in section 4, not into a fix. Anything you could not determine goes there as a question. Start the findings log: one entry per suspected bug, design smell (tangles, hot spots, overloaded terms), risk and missing safety net, each with the step that caught it.
14. **Present the plan and run the decision interview.** Summarize the map in a few lines, show the slice list with the reasoning for the order, and point out the riskiest assumptions. Ask the questions of section 2c one at a time, each with its options, recommendation and reason; record each answer with its date and reasoning (one commit per decision keeps the reasoning reviewable). Revise until the human approves. Then set **Status: approved**.

## Quality bar

- Every claim in the map points to a file path. No guessing about code you did not read; list what you did not read.
- Module names come from the domain, and match the `vocabulary.md` style.
- Each slice is small enough to review in one sitting. If a slice touches more than one module or more than a handful of callers, split it.
- Data migrations, auth and tenant isolation, concurrency, transactions that cross modules, and anything irreversible are separate slices or explicit review points marked for human review.

## Handoff

Once the plan is approved, commit it and end the session with the closing block of `docs/seams/workflow.md`. Next, in a new session, is stage 2 of `seams-init` (decision files, test tooling and gates, adapted to the plan), so the first slice lands under gates. After it, migration proceeds one slice at a time with `seams-migrate`.
