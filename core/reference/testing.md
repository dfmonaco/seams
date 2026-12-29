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

**If an AI model answers a need, read `evals.md`.** These tests can check the form of its answer, not whether it is right.

## Fast and full wiring

Step definitions call the inbound interface, so they can't tell what sits behind the module. The same feature files run twice:

- **Fast wiring:** external services faked, on every push. It catches a broken rule.
- **Full wiring:** the real adapters in test mode, before merge. It catches parts that work alone but fail together.

The full wiring only builds real adapters. It never wraps one, replaces its answers or imports a fake. To check what reached the provider, ask the provider.

It may do one thing more: set the clock, when a scenario needs an exact time. Use the test runner's own tool for it, so the real clock adapter still answers and no fake is imported.

## Isolate each test's data

Run each test in a transaction and roll it back. When the code under test opens its own connection or transaction (a queue worker, a write that also saves an event), a rolled-back test hides its data from it: commit for real, and empty the tables before each test.

**The owner of a table also writes its test data.** A module's tests ask the owner to store what they need, and never insert it themselves.

## Can the tests fail?

Coverage proves that code ran, not that a test can fail. Mutation testing breaks the code on purpose and expects some test to fail. It changes operators and values, not meaning, so the reviewer breaks the code too.
