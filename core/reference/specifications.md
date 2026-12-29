# Specs

An instruction always leaves gaps, and an agent fills them with plausible guesses. A spec closes them before code exists.

**The human owns what correct means; the agent owns how to build it.** The agent drafts, the human approves, and once approved the agent never edits a spec to make it pass.

## The parts of a spec

A module connects to the outside through what it offers and what it needs, and adapters stand on both sides. A spec has the same parts:

| | Offers | Needs | Adapters |
|---|---|---|---|
| Specifies | One use case, through its inbound interface | One outbound interface for each need | What calls the use case, and what answers each need |
| Written as | A feature file: rules, with a scenario for each | A contract suite for each need | A list of behaviors for each inbound adapter; an outbound one follows the contract suite of its need |
| Run against | The real use case | Every outbound adapter, the fake included | The inbound adapter, with a fake use case |

The human sees them under five headings, always in this order: **Offers, Needs, Adapters, To decide, Assumed.** One approval covers them all, with every recommendation and assumption that the human doesn't change. A short summary comes first. The skill `seams-specify` has the layout, which every spec copies.

**A need never says what answers it.** The use case doesn't know, so the answer can change without touching it. The adapters part says it, with its kind, which decides what tests may use:

| Kind | In tests |
|---|---|
| Our own table or files | Real |
| Another module | Real |
| Outside service, an AI model included | Fake, if the human approves it |
| The clock or randomness | Fake, if the human approves it |

## One name, four files

Every interface comes in a set of four, under one name:

| Role | Inbound, one set per use case | Outbound, per need |
|---|---|---|
| Spec (agent drafts, human approves) | `process-payment.feature` | `payment-gateway.contract.<ext>` |
| Test (agent writes) | `process-payment.steps.<ext>` | `stripe-payment-gateway.test.<ext>` |
| Interface (agent writes, human reviews) | `process-payment-interface.<ext>` | `payment-gateway.<ext>` |
| Implementation (agent writes) | `process-payment.<ext>` | `stripe-payment-gateway.<ext>` |

Outbound has one spec and one interface per need, with a test and an adapter per technology, the fake included. The conventions gate finds by name what is missing.

The domain is in no set, because several use cases share its rules. It lives in `domain/` by concept (`payment.<ext>`), and the sentence of each `Rule:` names the domain tests that prove it.

## Feature files

```gherkin
@payments
Feature: Process payment
  As a customer
  I want to pay for my order
  So that it can be shipped

  Rule: Amounts must be positive

    @PAY-123
    Scenario: Reject a zero amount
      Given a pending order
      When the customer pays 0
      Then the payment is rejected
```

- One feature file, one use case, with the same name.
- A `Rule:` is one sentence. Each scenario is one concrete example of it, named after the outcome.
- Domain words ("the customer pays"), never screen words ("click Pay").
- One `When` per scenario. If you need two, you have two scenarios.
- Tag each scenario with the story that asked for it. The story is temporary; the spec stays.
- Cover the edges each rule implies: zero, negative, duplicate, wrong state, missing permission.

A step definition is one more inbound adapter: it calls the inbound interface, never the screen. So a scenario fails only when a rule is broken.

## Contract suites

One suite per need, in the module's words. It states what types can't:

- **It works:** the normal answer.
- **Nothing found:** what comes back when there is no match, if that can happen.
- **Each failure, as a result:** never the provider's own error.
- **No answer:** a result of its own, because the work may have been done.
- **The same request twice:** done once, if the operation changes something.

## Inbound adapters

A web form refuses a text that is too long; a chat has no form. Details like these belong to one inbound adapter, so they never go in the feature file. The test: **would it change if the request arrived another way?** If not, it is a rule.

The list says, in one plain sentence each, what this adapter asks for, what it refuses before the use case runs, and what the caller gets for each result. It is approved with the spec, goes in the message of the commit that adds it, and then its sentences name the tests of the adapter. The pull request's description repeats it. An inbound adapter that is added later needs only its own list.

A use case that only other modules call has no inbound adapter: each of them calls it through an outbound adapter of its own.

## When there is no business rule

A technical piece, such as a queue or a cache, wouldn't exist on paper, so it has no feature file. Its spec is a list of behaviors in plain words, approved like any other, and its tests carry those names. Wherever these files ask for a scenario, an approved behavior of that list counts as one.

## When a spec is too much

A spike needs none. A trivial change, such as copy, config or a rename, needs no new spec. Everything else starts with one (see `workflow.md`).
