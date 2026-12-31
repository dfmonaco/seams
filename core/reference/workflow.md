# Workflow

**Split the work by phase, not by agent.** Each phase has one objective and its own instructions. Gates decide when a phase is done. What one phase leaves for the next is in the files and the commits, never only in a conversation, so nothing is lost when a new session takes over. Review always starts with a clean context: it needs eyes that didn't write the code.

```
specify → human approves the spec → implement → refine → verify → review → merge lane → human approves the pull request
```

A red gate sends the work back to implement. Review findings send it back to refine.

## Phases

| Phase | Output | Done when | Never |
|---|---|---|---|
| Specify | A feature file; a contract suite per new need, with an eval if an AI model answers it; a list of behaviors per new inbound adapter | The human approves the spec | Write code, or invent a rule without asking |
| Implement | The missing files of each set of four, test first | Scenarios, contract suites and domain tests pass | Edit the spec, or fake anything inside the module |
| Refine | Better design, same behavior | The gates are green, and no test expectation changed | Change behavior, or a test to fit the code |
| Verify | The gates command | Every fast gate is green | Skip a check |
| Review | Findings, from a fresh context | Each finding is fixed, recorded or dismissed | Edit code, or review its own work |

A phase ends when something proves it is done, not when the agent says so.

## Sessions

A long session fills with things that the next phase doesn't need. So a use case takes two, each with a clear end:

| Session | Phases | Ends when |
|---|---|---|
| Specify | Specify | The spec is approved, and committed on a new branch named after the use case |
| Build | Implement, refine, verify, review | The pull request is reviewed and ready, every comment of an automated reviewer is resolved, and all the checks are green. Keep the session until the merge, in case the human asks for a change |

A new application also has one session for the brief and one for each stage of `seams-init`. A migration has one for each slice. A spike or a trivial change needs only one, and the human can always ask the agent to go on in the same session.

**The build session runs its own review, in a subagent.** A subagent starts with a clean context, and gets only the pull request and the skill `seams-review`. An explanation from the agent that wrote the code would bend its judgment. So the human looks once, at a pull request that is already reviewed. This includes critical logic. Use a separate session only when the tool has no subagents.

**Every session ends with the same closing block,** so the human knows what is done, what comes next and when to stop:

```markdown
**Done:** the spec of `cancel-order` is approved and committed
**Branch:** `cancel-order`, on this machine
**Next:** build it. Open a new session and say "Continue"
**This session:** you can close it
```

"Continue" is enough, because the new session finds the next step in the files and the branches, with the table "What's next" of `AGENTS.md`. If it needs an explanation, something is missing in the files: put it there. A review in its own session is the exception: the block ends with a text to paste, to ask for the review and then to bring back its findings in full, because no file has them.

## Three layers

| Layer | Where | Job |
|---|---|---|
| Constitution | `AGENTS.md` | What is never negotiable |
| Skills | `.agents/skills/seams-*` | How to do each phase |
| Gates | The gates command and CI | Proof that it was done |

Anything that matters moves into a gate as soon as it can be checked. When an agent fails, fix the guard, not only the code: the same mistake should not be possible twice.

## Stop and ask

**The human is there at the beginning, with the spec, and at the end, with a pull request that is ready.** In between, three things, and only three, bring the agent back: the spec looks wrong, the change stops being local, or the same gate is still red after three attempts. `AGENTS.md` says what to bring for each.

**The agent decides everything else.** A case the spec doesn't cover, a finding of the review and a comment of an automated reviewer are decisions, not questions. It takes the option it would recommend: the simplest safe one that respects the approved spec. Safe means that nothing is lost, exposed or guessed. If the spec itself has a weak point, the agent keeps to it and says so.

**Every decision is in the pull request, under "Decisions":** what was decided, why, and the option left out. The human approves them all by merging, or asks for a change.

## Is it worth fixing?

**Not every real problem deserves code.** Each finding of the review and each comment of an automated reviewer gets one verdict: fix, record or dismiss. Judge it in this application, at its size, with two questions: how likely is it, and what damage does it do? Damage is serious when it loses or exposes data, breaks a rule of the spec or stops the application.

| | Small damage | Serious damage |
|---|---|---|
| **Likely** | Fix it if it's cheap, otherwise record it | Fix it |
| **Unlikely** | Dismiss it | Fix it if it's cheap, otherwise record it |

- **The fix is smaller than the problem.** If it needs an interface, a table or a mechanism that the spec doesn't have, record it, even when the damage is serious: the human decides at the end if it needs a change of its own.
- **Some problems aren't the application's job.** A flood of requests is stopped in front of it, for example by a firewall. Write no code. If `docs/seams/foundations.md` already says what protects it, that is the answer; otherwise, record that something has to.
- **A comment on style, or on something the scenarios and gates already cover, is dismissed.** So is the next edge case of a chain that each fix makes longer.
- **Record** means one line where it won't be lost. Serious damage goes under "Decisions" in the pull request. The rest goes in an issue or, in a migration, in the plan or `docs/seams/FINDINGS.md`.

## Scale it to the risk

Choose the simplest mechanism that gives enough evidence for the risk. Decide it before you start.

| | Spike | Trivial change | Routine feature | Critical logic |
|---|---|---|---|---|
| Example | Thrown away, never merged | Copy, config, a rename | The default | Money, access, concurrency |
| Phases | Implement | Implement, then the human approves the pull request | All | All, and the human reviews the domain model |
| Gates | Types and lint | All ten | All ten | All ten, with stricter mutation (90%) and more journeys |

Some changes always need the human, whatever their size: security, transactions, migrations and anything that can't be undone.

## A focused task names its boundary

- the target module and its interfaces
- the files to follow as an example
- the allowed edit scope
- the approved spec
- the gates command

Anything outside the scope is reported, not changed.

Context, change and blast radius are independent: a one-line change to a shared authorization rule can break the whole system. Minimize unnecessary scope, not lines. And a boundary is not a sandbox: an agent can stay inside its module and still break a neighbour, by changing behavior without changing a signature or by writing to shared tables.

## Review the shape of a change

The gates already checked the lines. A new module, a new public interface or a new dependency between modules is what needs the human's attention. So every pull request carries a short note on its architecture impact, written by the agent, and a map generated from the imports, never drawn by the agent. The human compares the two. The description is the whole report, so nobody has to read the session.

Both are in the description before the human is asked to look. The agent opens the pull request as a draft. When the fast lane is green and the review is done, one command draws the map, puts it in the description and marks the pull request ready for review, which starts the merge lane. If the repository has an automated reviewer, such as Copilot, the agent also handles its comments: it fixes the ones worth it, and answers and resolves all of them. The human is asked to look only then, with the merge lane green too. After that, the pre-push hook keeps the map up to date.

## Parallel work

Run agents in parallel only on independent modules, with stable interfaces and separate edit scopes. Each works on its own branch and in its own worktree, through the same workflow. One agent stays the default for work that is tied together.

## Agents copy what they see

A good example is imitated, and so is a shortcut. Early on, invest in conventions, a few good examples and checks. Keep the checks forever, and add one whenever a new kind of code appears.

## Never build for a need you don't have

Add a boundary early; add an abstraction only when it isolates something. An interface earns its place with a single implementation. Each need has one real adapter, because every one has to be written, tested and maintained. A second provider, a second deployable, events and a workflow engine need a reason today.

## New applications

A new application starts with `seams-brief`, once. It interviews the human and writes a short brief with a diagram of the modules and the slices to build them in, for the human to approve. Then stage 2 of `seams-init` proposes the foundations, what the application is built on, and installs the gates. A slice is one to three use cases that end in something to try. Each use case goes through the phases above, with its own spec and pull request.

## Existing applications

Existing code starts with `seams-assess`, which writes a migration plan for the human to approve. Then `seams-migrate` moves one slice per run, through the same phases. See `migration.md`.
