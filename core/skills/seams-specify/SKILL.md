---
name: seams-specify
description: Turn an unstructured request into the spec of one use case, a Gherkin feature file, a contract suite for each new need and a list of behaviors for each new inbound adapter, for the human to approve before any code is written. Use at the start of any new behavior or behavior change in a seams project, when the user describes what they want, files a story, or asks to "spec", "specify" or "write scenarios" for something.
---

# Specify

**Purpose:** turn the human's description into an approved spec.
**Output:** `features/<use-case>.feature`, for each new need its contract suite and the interface it needs to compile, and for each new inbound adapter its list of behaviors.
**Done when:** the human approves the whole spec, once.
**Never:** write other code, or invent a rule without asking.

An instruction always leaves gaps. Your job is to find them and ask, so nothing is left for the implementation to guess. A spec says what the use case offers, what it needs, and which adapters connect it to the outside.

Read first: `docs/seams/specifications.md`, `docs/seams/vocabulary.md`.

## Steps

1. **Scale it.** Choose the risk column in `docs/seams/workflow.md` and say why. A spike or a trivial change needs no spec. A technical piece without a business rule gets a list of behaviors instead of a feature file: in step 5, write one plain sentence for each behavior, and in step 8 show the list under **Offers**. Once approved, it becomes the names of the tests, and the pull request's description repeats it. A new inbound adapter for a use case that already has its spec needs only its questions from step 4, and steps 7 to 10.
2. **Locate it.** Name the module and the use case (verb first, kebab-case: `cancel-order`). If the project has a brief (`docs/seams/brief.md`), take the module from it, and the next use case unless the human names another; a module that isn't there changes the brief first. A new project with no module and no approved brief starts with `seams-brief`. One feature file specifies one use case. If the request holds several, propose splitting it and specify one at a time.
3. **Read what exists:** the module's feature files, contract suites, domain and vocabulary. Reuse their words. If the spec already exists, you are proposing a change to an approved file: show it as a diff and ask for the same approval.
4. **Ask about the gaps,** in one batch, before drafting: wrong states, duplicates, zero and negative values, permissions, money units, what happens when something fails halfway or the last save fails, what stops a step that never ends, and what the user gets when each need fails while the others work. Then, apart from those, ask about each new inbound adapter: what it asks for, what it refuses, who may use it, and what each result looks like there. Don't answer them yourself.
5. **Draft the feature file.**
   - The story (As a / I want / So that) under `Feature:`.
   - One `Rule:` per business rule, as a sentence.
   - Scenarios under each rule, named after the outcome and tagged with the story.
   - Domain words, never screen words. One `When` per scenario.
   - The edges each rule implies.
   - Each need failing on its own, when the use case has to deal with it. "Everything is down" stops at the first need and proves nothing about the next.
   - When a result comes from two sources, a scenario that only passes with each one.
6. **Draft a contract suite for each new need.** A need is something outside the module that the use case asks for: a provider, a table, the clock, another module. Saved data is easy to miss: if the use case saves or reads something, that is a need, even when the module owns the table. Reuse an existing interface when it already says it. Write the interface in the module's words, adding only what this use case needs. The suite states:
   - the normal answer
   - what comes back when nothing is found, if that can happen
   - each failure, as a result
   - no answer, if the call crosses a network
   - the same request twice, if it changes something

   If the need should have a fake, say so and why. The entry in `fakeable.json`, which also says if an AI model answers it (`aiModel`), goes in only with the approved spec.

   If an AI model answers the need, draft its eval too (see `docs/seams/evals.md`): the cases with their expected answers, the goal, and the mistakes that are dangerous. Ask which ones those are.
7. **Choose the adapters.** For each need, say what answers it: our own table or files, another module, an outside service, the clock or randomness. If the project has `docs/seams/foundations.md`, follow it. When this use case needs a row that is still to decide, or that is missing, put your recommendation under **To decide**, and update the table in the commit of the approved spec. For each new inbound adapter (a web form, an API, a chat, a queue, a scheduled job), write one plain sentence for each behavior: what it asks for, what it refuses before the use case runs, and what the caller gets for each result. What holds for every inbound adapter is a rule, and goes in the feature file.
8. **Present the spec for approval.** Copy the layout below exactly: the same summary, headings, order and line under each heading. Only the content changes, and an empty heading says "None".
   - **Summary:** the use case, its module, its risk column with the reason, and one sentence on what it does.
   - **Offers:** the rules first, one sentence each, then the feature file in full. Say which scenarios to read first: the ones where another behavior was just as reasonable.
   - **Needs:** each need by name, with the behaviors of its contract suite in plain words, and never what answers it. If an AI model will answer it, add the cases and the goal of its eval. A need whose contract doesn't change is listed by name only; if it changes, show the behaviors that are new or different.
   - **Adapters:** the list of each new inbound adapter, or "None" and the modules that call the use case. Then a table with what answers each need, its kind, and whether tests use the real thing or a fake.
   - **To decide:** only real choices, where another answer is reasonable and would change the result. Each one has your recommendation and its reason.
   - **Assumed:** what you took for granted, one line each.

   The draft already follows every recommendation and assumption, so approving it accepts them all.

   Show no interface, test code or JSON unless the human asks. If the change makes an approved spec shorter, list each check that is lost. When you present a spec again, a part that didn't change takes one line, "Unchanged", unless the human asks for the whole spec. Revise until the human says it is approved.
9. **Commit the approved spec on its own,** before any implementation, so a later edit to it is easy to see. First create a branch named after the use case, unless you are already on one for it: update the main branch with `git pull --ff-only --prune`, delete the local branches it already contains with `git branch -d`, never `-D`, and start from there. The **Adapters** part goes in the commit message in full, word for word, even if the last draft only said "Unchanged": its lists have no file until the tests carry their sentences. When the spec has no file, as for a new inbound adapter alone or a technical piece, make an empty commit (`git commit --allow-empty`) with its lists in the message. The pre-commit hook accepts a spec without code; the gates command, which runs before a push, doesn't until the code exists, so the branch stays on this machine for now. Leave the inbound interface for later: it tells the gate that the use case has been started. If the spec adds an operation to an interface that already has adapters, the code no longer compiles: add the operation to each adapter, the fake too, with a body that only throws "not built yet", and commit it with the spec.
10. **End the session** with the closing block of `docs/seams/workflow.md`. Next is `seams-implement`, on this branch, in a new session. Go on in this one only if the human asks.

## The layout

The content is short on purpose: a real spec also has a scenario for each need that fails.

````markdown
# Spec: cancel order

- **Use case:** `cancel-order`
- **Module:** `orders`
- **Risk:** critical logic, because it returns money

A customer cancels an order that hasn't been shipped, and gets the money back.

## 1. Offers

*What the use case does, whoever calls it. The domain and the use case keep these rules.*

1. A shipped order can't be cancelled.
2. A cancelled order that was paid is refunded.

Read first: "Refund a paid order".

```gherkin
@orders
Feature: Cancel order
  As a customer
  I want to cancel an order I no longer need
  So that I am not charged for it

  Rule: A shipped order can't be cancelled

    @ORD-42
    Scenario: Cancel a pending order
      Given a pending order
      When the customer cancels the order
      Then the order is cancelled

    @ORD-42
    Scenario: Reject cancelling a shipped order
      Given a shipped order
      When the customer cancels the order
      Then the cancellation is rejected
      And the order is still shipped

  Rule: A cancelled order that was paid is refunded

    @ORD-42
    Scenario: Refund a paid order
      Given a paid order
      When the customer cancels the order
      Then the order is cancelled
      And the customer is refunded
```

## 2. Needs

*What the use case asks for, through its outbound interfaces. It doesn't know what answers.*

**Orders**
- finds an order by its id
- finds nothing for an unknown id
- saves a cancelled order
- reports a refused save as failed, and saves nothing

**PaymentGateway**
- refunds a charged order
- refunds the same order only once
- reports an order that was never charged as not charged
- reports a lost answer as unknown

## 3. Adapters

*What connects the use case to the outside: who calls it, and what answers each need.*

**Inbound: web page**
- asks for a reason, which can be left empty
- refuses a reason of more than 500 characters
- says that a shipped order can't be cancelled, and how to return it
- says to try again when the order couldn't be saved

**Outbound**

| Need | Answered by | Kind | In tests |
|---|---|---|---|
| Orders | Postgres | our own table | real |
| PaymentGateway | Stripe | outside service | fake |

## 4. To decide

1. **Must the customer give a reason?**
   - **Recommended:** no, because people who are forced to answer write anything.

## 5. Assumed

- An order is cancelled whole, never in part.

---

**"Approved" accepts every recommendation and everything assumed.** To change something, name it: "approved, but 1: yes".
````

## Red flags

- A step mentions a button, page, field or URL: rewrite it in domain words.
- A scenario would change if the request arrived another way, such as a chat or an API: move that detail to the list of that inbound adapter.
- The use case saves or reads something, and no need says so: add the need and its contract suite.
- A contract test uses the provider's words or errors: rewrite it in the module's.
- A scenario has two `When`s: split it.
- You chose a behavior the human never mentioned: put it under **To decide** or **Assumed**.
- A need says what answers it, such as a table or a provider: that belongs under **Adapters**.
- You added a method that this use case doesn't call: leave it out. Keep the methods that other use cases of the module call.
