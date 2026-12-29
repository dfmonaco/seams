---
name: seams-brief
description: Interview the human about a new application and write its brief, one short document with the purpose, a diagram of the modules and their use cases, the slices to build them in and what is left out, for the human to approve before any spec. Use at the start of a new project, when the user describes an application to build from zero, asks where to start or which modules it needs, or before running seams-specify in a new project that has no approved brief.
---

# Brief

**Purpose:** turn an idea for an application into modules and an order to build them in.
**Input:** the human's description, even two sentences, with the seams agent layer installed.
**Output:** `docs/seams/brief.md`, short enough to read in a few minutes.
**Done when:** the human approves it.
**Never:** write code or a spec, choose tools, or invent a fact about the business.

The modules are the most expensive decision to change later, and no gate can say if they are the right ones. So the human decides them, before the first spec.

Run it once, after stage 1 of `seams-init`. An existing application uses `seams-assess` instead. Read first: `docs/seams/architecture.md`, `docs/seams/vocabulary.md`.

## Steps

1. **Ask about the business,** in one batch, only what the description doesn't answer. Ask a second time only about what the answers opened.
   - Who uses it, and what do they do today without it?
   - Which language do its users read and write, and in what tone?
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
   - A test suite is not a module either, and neither are the evals that measure an AI model's answers: they are tools for whoever builds the application.
   - When you doubt between one module and two, keep one, and say what would make you split it. One module can be the right answer for the whole application.
3. **Group the use cases of the first version into slices, in order.** A slice is one to three use cases that end in something the human can try. Each use case is still small enough for its own spec and pull request, and leaves the application working. Start with the shortest path to the first useful result. A use case comes after the ones whose data it needs. Between two that could go next, take the one you know less about, such as one that depends on an outside service. When a slice depends on an AI model's answers, that same slice measures them. For everything the application does alone, ask what happens when it can't do it or gets it wrong, and which use case lets a person fix it.
4. **Draw the modules** with the diagram in the template. Change the names, never the format:
   - A box has, in this order: the module's name, the question it answers, its use cases, the data it owns, and the outside services it uses, if any.
   - Every use case of the first version is in one box. `▸` means that a person starts it, `⚙` that it runs on its own.
   - A dotted arrow goes from a person to each module they use. A solid arrow goes from a module to each module it needs. Write the dotted arrows first, and list them all in `linkStyle`, counted from 0.
   - Under the diagram, write the real case as a line of use cases. The arrows show who needs whom, not what happens first.
5. **Write the brief** with the template below. Keep it short: the details of each rule belong in the feature files.
6. **Present it for approval.** Show it in full. Say which cut between modules you are least sure of, the closest alternative, and why you didn't choose it. Write every assumption the human hasn't confirmed in the brief, under `To confirm`, and move each answer to the section it belongs to. Revise until that list is empty and the human says it is approved, remove the section, set the status, and commit it on its own.

End the session with the closing block of `docs/seams/workflow.md`. Next is stage 2 of `seams-init`, in a new session: the foundations, which say what the application is built on, and the gates. After it comes `seams-specify` for the first use case.

## Template

The diagram is filled in with a small shop, to show the format.

````markdown
# Brief: <application>

**Status:** draft | approved <date>

## Purpose
<Who it is for, what they can do with it, and why that is better than today. Two or three sentences.>

## What must always hold
- <The few rules that shape the whole application, one sentence each>

## Modules

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 420, "nodeSpacing": 40, "rankSpacing": 50}}}%%
flowchart TB
  customer(["Customer"])
  shop(["Shop staff"])

  orders["<b>orders</b><br/><i>What did the customer buy?</i><br/><br/>▸ place-order<br/>▸ list-orders<br/><br/>owns: orders"]
  catalog["<b>catalog</b><br/><i>What do we sell?</i><br/><br/>▸ add-product<br/><br/>owns: products, prices"]
  payments["<b>payments</b><br/><i>Was it paid?</i><br/><br/>⚙ process-payment<br/><br/>owns: charges<br/>outside: payment provider"]

  customer -.-> orders
  shop -.-> orders & catalog
  orders --> catalog & payments

  classDef person fill:#d5eeea,stroke:#0d8a7e,stroke-width:2px,color:#1c2b2a
  classDef module fill:#ffffff,stroke:#5b6b69,stroke-width:1.5px,color:#1c2b2a,text-align:left
  class customer,shop person
  class orders,catalog,payments module
  linkStyle 0,1,2 stroke:#0d8a7e,stroke-width:2px
```

▸ a person starts it · ⚙ it runs on its own · dotted arrow: uses · solid arrow: needs

**A real case:** `<use-case>` → `<use-case>` → `<use-case>`

- **<module>:** <its responsibility, one sentence>

<The cut that was hardest to decide, the closest alternative, and why it is this way.>

## Slices

| Slice | Use cases | What you can try at the end |
|---|---|---|
| 1. <Name> | `<verb-first-name>`, `<verb-first-name>` | <What someone can do now> |

## How it runs
<Pages, an API or both; work that runs in the background; a stack, if the human asked for one.>

## Not in the first version
- <What is left out, and why>

## To confirm
- <Each assumption the human hasn't confirmed. Empty before approval>
````

## Example

In the diagram above, `orders` and `payments` are two modules because they change for different reasons: `orders` with how customers buy, `payments` with how money is collected. The rest of that brief:

**A real case:** `place-order` → `process-payment` → `list-orders`

| Slice | Use cases | What you can try at the end |
|---|---|---|
| 1. Take an order | `add-product`, `place-order`, `list-orders` | A customer orders a product, and the shop sees it |
| 2. Get paid | `process-payment` | The order is paid, or shows why it wasn't |

## Afterwards

The brief says where to start, and the feature files say what is built. A new module, or data that moves to another owner, changes the brief first, with the human's approval. A new use case inside a module doesn't.

## Red flags

- A module is called `api`, `ui`, `database` or `utils`: name what it is responsible for.
- Two modules need each other in every step: they are probably one.
- You wrote a rule or a fact that the human never said: turn it into a question.
- The first slice ends in nothing that someone can try: find a shorter path.
- The brief has no diagram, or a use case is in the slices and not in the diagram: finish it before you present it.
- The brief names an interface, a table column or a library: leave it for the spec or the foundations.
