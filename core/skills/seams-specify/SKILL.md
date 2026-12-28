---
name: seams-specify
description: Turn an unstructured request into the spec of one use case, a Gherkin feature file plus a contract suite for each new need, for the human to approve before any code is written. Use at the start of any new behavior or behavior change in a seams project, when the user describes what they want, files a story, or asks to "spec", "specify" or "write scenarios" for something.
---

# Specify

**Purpose:** turn the human's description into an approved spec.
**Output:** `features/<use-case>.feature`, and for each new need its contract suite and the interface it needs to compile.
**Done when:** the human approves them.
**Never:** write other code, or invent a rule without asking.

An instruction always leaves gaps. Your job is to find them and ask, so nothing is left for the implementation to guess.

Read first: `docs/seams/specifications.md`, `docs/seams/vocabulary.md`.

## Steps

1. **Scale it.** Choose the risk column in `docs/seams/workflow.md` and say why. A spike or a trivial change needs no spec. A technical piece without a business rule gets a list of behaviors instead of a feature file: in step 5, write one plain sentence for each behavior, and in step 7 show the list in full. Once approved, it becomes the names of the tests, and the pull request's description repeats it.
2. **Locate it.** Name the module and the use case (verb first, kebab-case: `cancel-order`). If the project has a brief (`docs/seams/brief.md`), take the module from it, and the next use case unless the human names another; a module that isn't there changes the brief first. A new project with no module and no approved brief starts with `seams-brief`. One feature file specifies one use case. If the request holds several, propose splitting it and specify one at a time.
3. **Read what exists:** the module's feature files, contract suites, domain and vocabulary. Reuse their words. If the spec already exists, you are proposing a change to an approved file: show it as a diff and ask for the same approval.
4. **Ask about the gaps,** in one batch, before drafting: wrong states, duplicates, zero and negative values, permissions, money units, what happens when something fails halfway or the last save fails, what stops a step that never ends, and what the user gets when each need fails while the others work. Don't answer them yourself.
5. **Draft the feature file.**
   - The story (As a / I want / So that) under `Feature:`.
   - One `Rule:` per business rule, as a sentence.
   - Scenarios under each rule, named after the outcome and tagged with the story.
   - Domain words, never screen words. One `When` per scenario.
   - The edges each rule implies.
   - Each need failing on its own, when the use case has to deal with it. "Everything is down" stops at the first need and proves nothing about the next.
   - When a result comes from two sources, a scenario that only passes with each one.
6. **Draft a contract suite for each new need.** A need is something outside the module that the use case asks for: a provider, a table, the clock, another module. Reuse an existing interface when it already says it. Write the interface in the module's words, adding only what this use case needs. The suite states:
   - the normal answer
   - what comes back when nothing is found, if that can happen
   - each failure, as a result
   - no answer, if the call crosses a network
   - the same request twice, if it changes something

   If the need should have a fake, propose its entry for `fakeable.json`, which also says if an AI model answers it (`aiModel`); the human adds it.

   If an AI model answers the need, draft its eval too (see `docs/seams/evals.md`): the cases with their expected answers, the goal, and the mistakes that are dangerous. Ask which ones those are.
7. **Present them for approval.** Show the feature file in full, each contract suite as its list of behaviors, and each eval's cases and goal. Point out every assumption you couldn't confirm, and say which scenarios to read first: the ones where another behavior was just as reasonable. If the change makes an approved spec shorter, list each check that is lost. Revise until the human says it is approved.
8. **Commit the approved spec on its own,** before any implementation, so a later edit to it is easy to see. The pre-commit hook accepts a spec without code; the gates command, which runs before a push, doesn't until the code exists. Leave the inbound interface for later: it tells the gate that the use case has been started. If the spec adds an operation to an interface that already has adapters, the code no longer compiles: add the operation to each adapter, the fake too, with a body that only throws "not built yet", and commit it with the spec. Then stop, unless the human asked you to go on with `seams-implement`.

## Example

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
```

```
contract PaymentGateway
  it refunds a charged order
  it refunds the same order only once
  it reports an order that was never charged as not_charged
  it reports a lost answer as unknown
```

## Red flags

- A step mentions a button, page, field or URL: rewrite it in domain words.
- A contract test uses the provider's words or errors: rewrite it in the module's.
- A scenario has two `When`s: split it.
- You chose a behavior the human never mentioned: turn it into a question.
- You added a method that this use case doesn't call: leave it out. Keep the methods that other use cases of the module call.
