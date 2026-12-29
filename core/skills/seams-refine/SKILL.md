---
name: seams-refine
description: Refactor a green implementation in a seams project without changing behavior, until the gates command passes. Use after seams-implement makes scenarios pass, when gates are red on design issues (architecture, conventions, lint, mutation), or when the user asks to clean up, refactor or "make it right".
---

# Refine

**Purpose:** make it right without changing behavior.
**Input:** a green implementation.
**Output:** thin adapters, one decision in one place, functions within the complexity limit.
**Done when:** the gates command is green and no test expectation changed.
**Never:** change behavior, or change a test to fit the code.

Read first: `AGENTS.md`, `docs/seams/architecture.md`, `docs/seams/gates.md`.

## Steps

1. **Confirm green.** Run the scenarios, contract suites and domain tests. If anything is red, go back to `seams-implement`.
2. **Run the gates command.** Read every failure. Each one names what to fix.
3. **Refactor in small steps**, re-running tests after each:
   - **Adapters translate; they do not decide.** Move any decision found in an adapter or an entry point into the use case or the domain.
   - **One decision in one place.** If the same business rule appears twice, give it one home in the domain. If two pieces of code merely look alike but encode different decisions, leave them apart.
   - **Dependencies inward.** Fix any import the architecture gate flags by moving code or adding an interface the module owns, never by moving it into `shared/` to dodge the rule.
   - **Complexity within the lint limit.** Reduce complexity by expressing the logic better (extract a domain concept, replace conditionals with data, separate the decision from the technology), not by mechanically splitting functions. If a function is complex because the rule is complex, make sure scenarios or domain tests exercise its paths (mutation will tell you).
   - **One style.** Build every part the way the reference module does. Compose instead of inheriting. The exceptions are errors, and a class a framework requires you to extend, such as the test world.
   - **Names.** Use the vocabulary and naming rules. Rename to match the reference module.
   - **Remove what isolates nothing.** Delete pass-through layers and interfaces that protect no boundary.
   - **Less code, same seams.** Run the list in `seams-implement` ("Write the least code") over what was written: delete code no scenario, rule, contract or approved behavior needs, and replace hand-rolled code with what the codebase, the standard library or an existing dependency already does (a dependency only inside an adapter). Never cut a required interface, contract suite, fake, wiring, validation, error handling or security check to shrink the diff.
4. **Repeat** until the gates command is green. **After three attempts at the same gate, stop.** Bring the last failure, what you tried, and your best guess at the cause.

## Hard rules

- Behavior must not change. The feature file, contract suites and every test expectation stay exactly as they were. You may add tests; you may not weaken or delete them.
- If a gate cannot pass without changing a test, a threshold or a config, stop and explain. That is a human decision.
- No disable comments without a written reason, and prefer none.

## Handoff

When the gates command is green, write the "Architecture impact" note of the pull request: what is new or different between the parts, or "None". Never draw the map: a script makes it and puts it above the note. Open the pull request as a draft. Report what you changed and why, and confirm no test expectation changed (show `git diff --stat` on test and feature files). Add one or two lines on what you skipped or did not check.

## Review and end

When the checks of the draft are green, get it reviewed without waiting for the human:

1. **Run `seams-review` in a subagent with a clean context.** Give it only the pull request and the skill, with no explanation of your own. For critical logic, or if your tool has no subagents, end here instead, with the closing block of `docs/seams/workflow.md`: next is the review, in a new session, and this one stays open for its findings.
2. **Fix the clear findings.** You can't dismiss one. If you disagree with it, or it is a question for the human, leave it in the pull request's "Review" section with your recommendation. Then run the gates command until it is green.
3. **Get the serious fixes reviewed once more.** A finding is serious when it could lose or expose data, break a rule of the spec or stop the application. Run the review again with another clean context, the same way as in step 1, on those fixes only. Do it once: what it finds is fixed or left for the human, with no third review.
4. **Mark the pull request ready for review** once the gates are green on the last commit, only with the ready command of `AGENTS.md`, which adds the map first.
5. **Handle the automated review**, if the repository has a reviewer such as Copilot (the setup decisions say so, in `docs/seams/setup-decisions.md` or in the migration plan, or earlier pull requests show it). Wait for its review of the last commit, up to 15 minutes. If none arrives, say so in the pull request's "Review" section and go on. Then give each comment a verdict:

   | Verdict | When | Then |
   |---|---|---|
   | **Fix now** | The problem is real and likely, and the fix is worth the complexity it adds | Fix it in this pull request, and run the gates command |
   | **Record** | Right, but it belongs to a later change | In a migration, add it to the plan or `docs/seams/FINDINGS.md`. In a new project, open an issue |
   | **Dismiss** | Unlikely, a matter of style, already covered by the scenarios and gates, or the first of a chain of edge cases | Nothing |

   - **You decide, without asking the human.** An automated reviewer doesn't know the spec or the trade-offs, so many of its comments aren't worth a change. That is why you can dismiss these, but not a finding of `seams-review`. Only a comment that would change the spec, or that is a reason to stop and ask in `AGENTS.md`, waits for the human, with your recommendation.
   - **Reply on each thread, then resolve it:** the verdict, and the commit that fixes it or the reason. Only the ones that wait for the human stay open.
   - **Do one round.** If your fixes bring new comments, fix only real bugs, and give the others their verdict.
6. **When all the checks are green on the last commit, end with the closing block.** Next is the human: read the pull request, decide what waits for them, and merge it. The text to paste, for after the merge, starts the next use case with `seams-specify`.
