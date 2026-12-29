# Migrating an existing application

The goal is the same end state as an application built with seams from day one: modules with one responsibility, a domain that imports nothing, interfaces that each module owns, adapters at the edges, approved specs and gates. The route is different. An agent must never get there in one pass.

**A big-bang rewrite breaks every principle the framework rests on.** The blast radius is the whole application, nothing is verified along the way, and no human can review the diff. So migration happens in slices, each one small, verified and reviewable, with the application working after every slice.

## Two skills, two kinds of work

| Skill | Writes code? | Output | Done when |
|---|---|---|---|
| `seams-assess` | No, read-only | `docs/seams/migration-plan.md`: the current map and an ordered list of slices | The human approves the plan |
| `seams-migrate` | Yes, one slice per run | One slice moved into a gated module, one commit or pull request | Gates green, the human approves the change |

The order on an existing application: `seams-init` stage 1 installs the agent layer (skills, constitution, reference docs); `seams-assess` writes the plan; the human approves it; `seams-init` stage 2 installs the gates and test tooling adapted to the plan; then `seams-migrate` moves one slice per run. The gates wait for the plan because their configuration depends on what the assessment finds.

The approved plan is a human decision file, like `fakeable.json`: the agent proposes it, the human edits and approves it, and it is protected by CODEOWNERS. `seams-migrate` only works on a slice the plan lists, in the plan's order unless the human says otherwise.

## Principles

1. **Pin behavior before moving it.** Characterization tests record what the code does today, right or wrong, through its current entry points. They are written and green before any code moves, and they stay green through the move. A bug found while pinning is recorded in the plan. Moving code and changing behavior never share a commit.
2. **Strangle, don't rewrite.** The new module grows next to the old code. Old callers are redirected to the module's public interface one at a time; the old code is deleted only when nothing calls it.
3. **One slice, one boundary.** A slice is one use case or one outbound need: small enough to review in one sitting, large enough to leave a real boundary behind.
4. **Gates only ratchet forward.** Migrated modules are under every gate from the moment they exist. Legacy code is never held to a rule it cannot meet yet, and a migrated module never falls back out of a gate.
5. **Specify what was, then improve.** The feature file of a migrated use case first describes current behavior (from the characterization tests). A change of that behavior needs its own approval. A small one can go in the same pull request, when the human approves it with the slice's spec. The spec then says the new behavior from the start, and the code changes after the move, in its own commit. The pinned tests pass unedited after the move; after the change, exactly the tests it was meant to break fail, and only those are edited. A larger change waits for its own spec and its own pull request.
6. **Stop when a slice stops being local.** Shared tables, global state, cross-cutting auth or a migration that touches data are flagged and planned as their own slice, with human review.

## The ratchet

Module-first layout makes the ratchet mostly free: architecture and conventions rules match `src/<module>/...` paths, so they apply to migrated modules and not to legacy folders. Where both share a parent folder, list the legacy folders, never the modules: a forgotten legacy folder fails at once, and a forgotten module would pass unchecked. Two extra architecture rules keep the boundary honest during migration:

- **Modules never import legacy code.** A migrated module depends only on its own layers, other modules' index files and packages. If it needs legacy behavior, that behavior sits behind an outbound interface with an adapter that calls the legacy code: a temporary seam, removed when the legacy code is migrated.
- **Legacy code reaches modules only through their index.** Old callers switch to the public interface, never to a module's internals.

Fast-lane gates that work file by file (types, lint) apply to legacy code from day one at whatever level it can pass; the stack profile may start legacy folders on a relaxed config and tighten it as slices land. Each slice may tighten a threshold; none may loosen one.

## Findings log

A migration is also an audit, so it keeps a log that a new project doesn't have. Every phase appends what it found to `docs/seams/FINDINGS.md`: bugs, design smells, risks, missing safety nets, and **what caught each one** (the assessment, a gate, a characterization test, a review). Entries are never deleted; a fix updates the status with a link to its slice or pull request. The log is the evidence of what the architecture improved, finding by finding. Suspected bugs are recorded there and in the plan, and fixed only with the human's approval.

## Ordering slices

**Start from the data.** Give each table one owner, and order the slices so that modules never form a cycle and, where possible, a slice needs only modules that are migrated already.

Within that order, score each candidate slice and start with the best ratio of value to risk:

| Favors earlier | Favors later |
|---|---|
| Changes often (git history) | Rarely touched |
| Business rules tangled with I/O | Already isolated |
| Few callers, clear entry point | Called from everywhere |
| External dependency worth isolating (payments, email, AI APIs) | Shared mutable state, shared tables |
| Easy to pin with characterization tests | Hard to observe (timing, randomness, UI-only) |

The first slice should be low risk and representative: it sets the reference module that every later slice imitates (stake the young tree). Even when the stack profile ships a reference module, the first slice shows how this project's framework maps onto the layers. Pure rules that are already isolated are cheap wins: plan them as a small slice of their own or fold them into the slice of the use case that uses them.

Git history only helps when there is enough of it. On a young repository, or when most commits touch documentation, order by the other criteria and say so in the plan.

## Characterization tests

- **Pin at a border that the move won't touch**, such as the HTTP route, the database or the network. A test that replaces a part which the slice deletes has to be edited halfway, and then it proves nothing.
- Enter where the code is entered today: an HTTP route, a server action, a CLI command, a public function. Assert observable results: responses, stored data, calls to external services (through a recording adapter or the provider's sandbox), emitted events.
- Cover the paths the slice will move, including errors. Use coverage on the slice's code to see what is not pinned yet.
- Make nondeterminism explicit: freeze the clock, seed randomness, record external calls.
- They don't count for mutation. The module's own tests must notice every broken rule, because these will be gone. Name them `*.characterization.test.<ext>`: the mutation gate leaves that name out.
- They are temporary scaffolding. When the slice's feature file and use case tests prove the same behavior through the inbound interface, characterization tests that duplicate them are deleted in a later commit of the same slice, with the reason in the commit message. Tests at the old entry point that still protect how requests arrive become inbound adapter tests.
