<!--
seams migration plan. Written by seams-assess, approved and owned by a human
(CODEOWNERS). seams-migrate works only on slices listed here, in order.
Status values: planned | in progress | done | dropped
-->

# Migration plan: <application>

**Status:** draft | approved
**Assessed:** <date>, at commit <sha>
**Stack:** profile <stacks/<language>>, overlay <stacks/<language>/<framework> or none>; fit: full | partial (<what they do not cover>) | none

**Scope:** <app or package migrated; what is out of scope>
**Constraints:** <what this app shares with other consumers and no slice may change: schema, API contract, packages>
**Project rules migrated code keeps:** <from AGENTS.md / CLAUDE.md, or none>
**Not read:** <paths not read during the assessment>

## 1. Current map

### Entry points

| Entry point | Kind | Where |
|---|---|---|
| <POST /orders/{id}/payment> | HTTP route / server action / page load / CLI / job | <path> |

### Responsibilities (candidate modules)

| Responsibility | Code today | Business rules found | Data owned |
|---|---|---|---|
| <payments> | <paths> | <rules, in plain words> | <tables, stores> |

### Existing seams

| Seam | Where | Reuse in slice | Missing for seams |
|---|---|---|---|
| <code already isolating a dependency, such as a wrapper around a provider's SDK, and any test double> | <paths> | <slice> | <what it lacks: contract suite, an interface with only what the module uses, ownership by one module> |

### External dependencies and side effects

| Dependency | Used from | Kind | Fake allowed? (proposal for fakeable.json) |
|---|---|---|---|
| <Stripe API> | <paths> | network, paid | yes: not ours, costs money |

### Coupling hot spots

- <shared state, import-time singletons, god modules, tables written from several places, transactions across candidate modules, circular imports>
- <git history: what changes most, or "no signal" and why>

### Existing tests and gates

- <test runner, what is covered, CI today>
- <result of running the existing checks today; which stricter profile settings legacy code would fail>
- <eval harnesses, fixtures, golden data usable for characterization>

## 2. Target

- Modules: <module → responsibility>
- Outbound interfaces: <PaymentGateway-style names, owned by which module>
- Framework mapping: <where modules live, the framework's entry points, one composition root per process; or "covered by the stack profile">
- Legacy folders until migrated: <paths>
- Gates on day one: <which gates run on the whole repo now, which only on modules>

## 2b. Stack and gates

| Gate | Tool (from the profile and overlay) | Scope | Legacy handling |
|---|---|---|---|
| Types | <tool> | whole app / modules only | none / relaxed (<rules, count>) / baselined (<count>) / fixed first |

Gates not installed, and why: <none, or an opt-out from setup decision core.optional-gates, such as "mutation: opted out, reason">

## 2c. Setup decisions

Standard questions (from `core/reference/stacks.md` and the chosen manifests) and discovered questions (from this assessment). Each gets an answer, a date and one line of reasoning before the plan is approved.

| ID | Question | Recommended | Decision |
|---|---|---|---|
| <core.real-runs> | <question> | <default and why> | <answer, date, reason> |
| <discovered-1> | <question found by the assessment> | <recommendation> | |

## 3. Slices

Ordered by value and risk, safest valuable slice first. One slice per run of seams-migrate.

### Slice 1: <use case or dependency>

- **Status:** planned
- **Module:** <module, or "none (cross-cutting)" for a rename, schema or contract change>
- **Why now:** <changes often / rules tangled with I/O / isolates an external API>
- **Entry points pinned by characterization tests:** <list>
- **Moves:** <files or functions that move>
- **Creates:** <use case, inbound interface, outbound interfaces, adapters, fakes>
- **Callers redirected:** <list>
- **Risk:** low | medium | high, because <...>
- **Human review needed for:** <data migration, auth, concurrency, or none>

### Slice 2: ...

## 4. Open questions and bugs found

- <behavior that looks wrong; recorded here, not fixed during migration>

## 5. Log

| Date | Slice | Commit / PR | Notes |
|---|---|---|---|
