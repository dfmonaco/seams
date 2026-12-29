---
name: seams-review
description: Independent review of a seams change in a fresh context, producing findings only (naming, domain modelling, missing edge cases, adapter exceptions, scope) and never editing code. Use after the gates command is green and before the human approves the pull request, or when the user asks for a seams review. Run it in a fresh context (a subagent or a new session), never in the context that wrote the code.
---

# Review

**Purpose:** independent judgment where gates cannot decide.
**Input:** the diff, the spec and the constitution, in a fresh context.
**Output:** a list of findings.
**Done when:** every finding is fixed in Refine, or waits for the human in the pull request with a recommendation.
**Never:** edit the code under review, or review work written in the same context.

If you wrote this code in this context, stop: this review needs a fresh context. Run it in a subagent, and give it only the pull request and this skill. For critical logic, or if your tool has no subagents, ask the human to run it in a new session.

## Gather

- The diff against the main branch.
- The approved spec: the feature files and contract suites touched, and the commit that approved them. For a technical piece, and for each inbound adapter, the list of behaviors in the pull request's description.
- `AGENTS.md` and `docs/seams/` (architecture, testing, vocabulary).
- The reference module, for comparison. If this change is the project's first module, be stricter with it: every later module copies it.

Do not read beyond what the review needs.

## What to check

The gates already prove types, lint, imports, the sets of four, tests and mutation. Do not repeat them. Look for what they cannot judge:

1. **The spec.** Did a feature file or contract suite change after its approval commit? In a migration, did the commit that moves the code edit a characterization test? Each is always a finding. Does the code do what each scenario says, and nothing the scenarios don't? Any behavior with no scenario behind it (for a technical piece or an inbound adapter, no sentence of its approved list)?
2. **Missing edges.** Cases the rules imply but no scenario covers: wrong states, duplicates, concurrency, failure halfway through, idempotency, money units, time zones. These become questions for the human, not new scenarios you write.
3. **Domain modelling.** Are business rules in the domain, named in the vocabulary? Is a concept missing that would make the rule obvious? Is any rule duplicated?
4. **Adapters.** Do they only translate, or do they decide? Does a call over a network have a time limit, and is a lost answer kept apart from a refusal? Is any logic left in an entry point?
5. **Fakes and wiring.** Does each fake fail, and come back empty, the way the real thing does? Does the full wiring run the real adapters without wrapping them or scripting an answer? It may only set the clock, when a scenario needs an exact time.
6. **Interfaces.** Does each one state behavior (units, repeats, every way it can end) and not just types? Is it in the module's words, or does it mirror the provider's API? Does the index file export only what the module offers? Is any interface isolating nothing?
7. **Names.** One word per concept, consistent with the vocabulary and the reference module.
8. **Data.** Does any query, SQL written as text and tests included, write another module's table? That is always a finding. If it reads one: is it in an outbound adapter, does the owner export the table, does the query follow the owner's rules about what may be shown, and is it clearly simpler than asking the owner? Does any transaction wait for an outside service?
9. **Scope.** Did the change leave its module, or touch a shared rule, a transaction, a migration or security? If so, flag it for human review regardless of the risk column.
10. **Break it on purpose, in a throwaway copy.** Make the mistakes that mutation doesn't: swap two results, skip a step, answer with somebody else's data, make a call hang or fail late. A mistake that no test notices is a finding.
11. **Test honesty.** Assertions that cannot fail, steps that assert nothing, tests that mirror the implementation instead of the rule.
12. **Evals** (`docs/seams/evals.md`). If the change adds or alters what an AI model answers: is there an eval, did its cases or its goal change after the human approved them, is a case copied into the prompt, and does the pull request show the result against the goal? Do the cases include the mistakes that would do the most harm?
13. **Excess code.** Hand-rolled code that the codebase, the standard library or a dependency the project already has does; a dependency used outside its adapter; a clever one-liner where a named concept or interface would be clearer. The list in `seams-implement` is the yardstick. Interfaces, contract suites, fakes and wiring that `docs/seams/architecture.md` requires are never excess, and never suggest cutting validation, error handling or security.

## The note for the pull request

If the pull request has an "Architecture impact" note, check it against the diff: every new module, public interface, need, adapter and dependency between modules is in it, and nothing else. A missing or wrong line is a finding.

If the pull request is already marked ready for review, run `python3 scripts/publish_architecture_map.py --check` from the project's folder. A map that is missing or of an older commit is a finding too.

## Automated review comments

When the pull request also gets comments from an automated reviewer (Copilot or similar), triage every one, once, before merging:

| Verdict | When | Then |
|---|---|---|
| **Fix now** | A bug, a gate that can be bypassed, a contradiction between documents, a slice that cannot be executed as written | Fix it in this pull request |
| **Record** | Right, but it belongs to a later slice or gate | In a migration, add it to the plan or `docs/seams/FINDINGS.md`. In a new project, open an issue in the repository |
| **Dismiss** | Speculative edge cases, style preferences, anything the scenarios and gates already cover | One line saying why |

Reply on each comment thread with the verdict and, for fixes, the commit. Do not chase new edge cases the comments only hint at: those are questions for the human.

## Output

A numbered list. For each finding:

- **Where:** `path:line`
- **What:** one sentence
- **Why it matters:** the concrete failure it could cause
- **Suggested fix:** one sentence, or "question for the human"

Order by severity. If there are no findings, say so plainly. Do not pad. End with the commit you reviewed, what you broke on purpose and which test noticed it, and one or two lines on what you did not check. The pull request's "Review" section repeats these.

A subagent returns the list to the session that built the change. A review in its own session ends with the closing block of `docs/seams/workflow.md`: next is to fix the findings, in the session that built the change, and this one can be closed. The text to paste has every finding in full. If there are none, it says so and asks to go on with the steps that are left.
