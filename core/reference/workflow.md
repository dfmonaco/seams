# Workflow

**Split the work by phase, not by agent.** Each phase has one objective and its own instructions. One agent moves through them, and gates decide when a phase is done. Handoffs between agents lose context; phases don't. Review is the one exception: it needs eyes that didn't write the code.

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
| Review | Findings, from a fresh context | Each finding is fixed, or dismissed by the human | Edit code, or review its own work |

A phase ends when something proves it is done, not when the agent says so.

## Three layers

| Layer | Where | Job |
|---|---|---|
| Constitution | `AGENTS.md` | What is never negotiable |
| Skills | `.agents/skills/seams-*` | How to do each phase |
| Gates | The gates command and CI | Proof that it was done |

Anything that matters moves into a gate as soon as it can be checked. When an agent fails, fix the guard, not only the code: the same mistake should not be possible twice.

## Stop and ask

Three things, and only three, bring the agent back to the human: the spec looks wrong, the change stops being local, or the same gate is still red after three attempts. `AGENTS.md` says what to bring for each.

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

The gates already checked the lines. A new module, a new public interface or a new dependency between modules is what needs the human's attention. So every pull request carries a short note on its architecture impact, written by the agent, and a map generated from the imports, never drawn by the agent. The human compares the two.

Both are in the description before the human is asked to look. The agent opens the pull request as a draft. When the fast lane is green, one command draws the map, puts it in the description and marks the pull request ready for review, which starts the merge lane. The human is asked to look when that one is green too. After that, the pre-push hook keeps the map up to date.

## Parallel work

Run agents in parallel only on independent modules, with stable interfaces and separate edit scopes. Each works on its own branch and in its own worktree, through the same workflow. One agent stays the default for work that is tied together.

## Agents copy what they see

A good example is imitated, and so is a shortcut. Early on, invest in conventions, a few good examples and checks. Keep the checks forever, and add one whenever a new kind of code appears.

## Never build for a need you don't have

Add a boundary early; add an abstraction only when it isolates something. An interface earns its place with a single implementation. A second provider, a second deployable, events and a workflow engine need a reason today.

## New applications

A new application starts with `seams-brief`, once. It interviews the human and writes a short brief with a diagram of the modules and the slices to build them in, for the human to approve. A slice is one to three use cases that end in something to try. Each use case goes through the phases above, with its own spec and pull request.

## Existing applications

Existing code starts with `seams-assess`, which writes a migration plan for the human to approve. Then `seams-migrate` moves one slice per run, through the same phases. See `migration.md`.
