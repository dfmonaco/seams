# Testing

Trust a test only after you have seen it fail. A test written after the code repeats the code's assumptions; a test seen failing first checks them.

## One test per part

| Test | Real | Faked | How many |
|---|---|---|---|
| Domain test | The domain | Nothing | Many, one per rule |
| Use case test | Use case, domain, SQL adapter and database | External services | One per scenario |
| Inbound adapter test | The adapter and a real request | The use case | A few per adapter |
| Outbound adapter test | The adapter and the real provider, in test mode | Nothing | One contract suite per need |
| End-to-end test | Everything, through the UI | Nothing | One per critical journey |

Every fake in one row is real in another, so no part goes unproven. When something breaks between the parts, test the part that broke on its own; more end-to-end tests are not the fix.

The conventions gate finds an adapter, a use case or a need without its test. It can't tell which domain files need one, so mutation testing covers the domain.

## Fakes

**Fake only external services, the clock and randomness.** They would make a test slow or unreliable. Your database, your files and your other modules stay real. Never fake anything inside the module under test, except the use case behind an inbound adapter test.

The human decides what may be faked, in `fakeable.json`.

- **Every fake is a claim; a real test must prove it.** A fake outbound adapter runs the same contract suite as the real one. A fake use case may only give answers that a scenario proves on the real one.
- **A fake must fail the way the real thing fails**, and come back empty the way it does. A fake that always succeeds hides every rule about failure.
- **A fake is a working stand-in**, not a mock with scripted expectations. Never replace a module with a mocking library.

## Evals, when an AI model answers

A contract suite proves that an AI model's answer has the right form, and that each failure is handled. It can't prove that the answer is right: the model can be wrong, and it can answer differently each time. **An eval measures how often it is right.** It is a test suite, not a module.

- **Every need that an AI model answers has an eval,** in `evals/<need>/`, built in the same pull request as its real adapter. When the answer also depends on what the use case looks up, the eval calls the use case.
- **The human approves the cases and the goal first,** with the spec. Start with 20 to 50 cases, each with its expected answer, taken from real failures when there are any. Include cases where the right answer is not to answer. The agent never changes a case or a goal, or copies a case into the prompt, to get a better result.
- **A dangerous mistake has its own number and its own goal,** so a good average can't hide it. It counts even if it happens in only one run.
- **It runs the real adapter, several times for each case.**
- **Code checks the answer whenever it can.** Another model judges only what code can't, and a person compares a sample of its verdicts with their own.
- **It runs again when the prompt, the model or its settings change,** with one command. The pull request shows the result against the goal, before and after.

An eval is a report, not a gate: it costs money, and the same code can get a different result. When it misses the goal, the human decides.

## Fast and full wiring

Step definitions call the inbound interface, so they can't tell what sits behind the module. The same feature files run twice:

- **Fast wiring:** external services faked, on every push. It catches a broken rule.
- **Full wiring:** the real adapters in test mode, before merge. It catches parts that work alone but fail together.

The full wiring only builds real adapters. It never wraps one, replaces its answers or imports a fake. To check what reached the provider, ask the provider.

## Isolate each test's data

Run each test in a transaction and roll it back. When the code under test opens its own connection or transaction (a queue worker, a write that also saves an event), a rolled-back test hides its data from it: commit for real, and empty the tables before each test.

**The owner of a table also writes its test data.** A module's tests ask the owner to store what they need, and never insert it themselves.

## Can the tests fail?

Coverage proves that code ran, not that a test can fail. Mutation testing breaks the code on purpose and expects some test to fail. It changes operators and values, not meaning, so the reviewer breaks the code too.
