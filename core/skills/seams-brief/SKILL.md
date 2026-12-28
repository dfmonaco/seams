---
name: seams-brief
description: Interview the human about a new application and write its brief, one page with the purpose, the modules, the order of the use cases and what is left out, for the human to approve before any spec. Use at the start of a new project, when the user describes an application to build from zero, asks where to start or which modules it needs, or before running seams-specify in a new project that has no approved brief.
---

# Brief

**Purpose:** turn an idea for an application into modules and an order to build them in.
**Input:** the human's description, even two sentences, with the seams agent layer installed.
**Output:** `docs/seams/brief.md`, one page.
**Done when:** the human approves it.
**Never:** write code or a spec, choose tools, or invent a fact about the business.

The modules are the most expensive decision to change later, and no gate can say if they are the right ones. So the human decides them, before the first spec.

Run it once, after stage 1 of `seams-init`. An existing application uses `seams-assess` instead. Read first: `docs/seams/architecture.md`, `docs/seams/vocabulary.md`.

## Steps

1. **Ask about the business,** in one batch, only what the description doesn't answer. Ask a second time only about what the answers opened.
   - Who uses it, and what do they do today without it?
   - What is the first result that would already be useful to someone?
   - Tell me one real case, from beginning to end. What goes wrong in it?
   - What must never happen?
   - What does a person decide, and what may the application do alone?
   - Which outside services and existing data does it depend on? Is any of the data private?
   - What is not part of it?
2. **Find the modules.** Group the rules and the data that change together, for the same reason, and name each group in the human's words. Where a word changes its meaning, there is a boundary. Then try the cut:
   - Each module has one responsibility, said in one sentence.
   - Each piece of data has one owner.
   - Follow the real case step by step: each step belongs to one module, and the modules that need each other form no cycle.
   - A screen, a table or a technology is not a module. An outside service is a need of the module that uses it.
   - When you doubt between one module and two, keep one, and say what would make you split it. One module can be the right answer for the whole application.
3. **Order the use cases of the first version.** Each one is small enough for one spec and one pull request, and leaves the application working. Start with the shortest path to the first useful result. A use case comes after the ones whose data it needs. Between two that could go next, take the one you know less about, such as one that depends on an outside service.
4. **Write the brief** with the template below. Keep it to one page: the details of each rule belong in the feature files.
5. **Present it for approval.** Show it in full. Say which cut between modules you are least sure of, the closest alternative, and why you didn't choose it. List every assumption the human hasn't confirmed. Revise until the human says it is approved, set the status, and commit it on its own.

Then go on with stage 2 of `seams-init`, and `seams-specify` for the first use case.

## Template

```markdown
# Brief: <application>

**Status:** draft | approved <date>

## Purpose
<Who it is for, what they can do with it, and why that is better than today. Two or three sentences.>

## What must always hold
- <The few rules that shape the whole application, one sentence each>

## Modules
| Module | Responsibility | Data it owns | Needs |
|---|---|---|---|
| <name> | <one sentence> | <data> | <other modules, outside services> |

<The cut that was hardest to decide, and why it is this way.>

## Use cases, in order
1. `<verb-first-name>` (<module>): <what someone can do once it exists>

## How it runs
<Pages, an API or both; work that runs in the background; a stack, if the human asked for one.>

## Not in the first version
- <What is left out, and why>
```

## Example

Two rows of a modules table:

| Module | Responsibility | Data it owns | Needs |
|---|---|---|---|
| orders | Decides what a customer can order, change and cancel | Orders | payments |
| payments | Charges and refunds, at most once | Charges | A payment provider |

They are two modules because they change for different reasons: `orders` with what the shop sells, `payments` with how money is collected.

## Afterwards

The brief says where to start, and the feature files say what is built. A new module, or data that moves to another owner, changes the brief first, with the human's approval. A new use case inside a module doesn't.

## Red flags

- A module is called `api`, `ui`, `database` or `utils`: name what it is responsible for.
- Two modules need each other in every step: they are probably one.
- You wrote a rule or a fact that the human never said: turn it into a question.
- The first useful result comes after the fifth use case: find a shorter path.
- The brief names an interface, a table column or a library: leave it for the spec or the gates.
