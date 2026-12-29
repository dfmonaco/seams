# Vocabulary

One word per concept. Use these terms in code, specs, tests, commit messages and prompts, and no synonyms.

## Architecture

| Term | Meaning |
|---|---|
| Module | One responsibility in one folder |
| Domain | What is true for the business, whoever asks; imports nothing |
| Use case | One thing a module does when asked, named verb first |
| Inbound interface | What a module offers; a use case implements it, inbound adapters call it |
| Outbound interface | What a module needs; a use case calls it, outbound adapters implement it |
| Adapter, inbound or outbound | Translates between a module's interface and the outside |
| Dependency | What code knows: an import |
| Flow | What calls what at runtime |
| Composition root | The one place that builds the adapters and connects them to the interfaces |
| Entry point | A file that the framework wants in a fixed place; it only forwards |

## Specs and tests

| Term | Meaning |
|---|---|
| Spec | The approved, executable description of what a module offers or needs |
| Brief | A short document about a new application, approved before its first spec: its purpose, its modules and its slices |
| Foundations | One table, approved after the brief: what a new application is built on, and what a library or a service does for it |
| Slice | A small piece of a plan that leaves the application working. In a brief, one to three use cases that end in something to try, each with its own pull request. In a migration, one use case or one outbound need, moved into a module in one pull request |
| Feature file | The spec of one use case, written in Gherkin |
| Contract suite | The spec of one need, run against every adapter, the fake included |
| Eval | Measures how often an AI model's answers are right, on cases with an expected answer that the human approved |
| Rule | One business rule, as a sentence, inside a feature file |
| Scenario | One concrete example of a rule |
| Step definition | Code that connects a step of a scenario to the inbound interface |
| Domain test | Proves the rules of the domain |
| Use case test | Runs the scenarios on the real use case and database, with external services faked |
| Inbound adapter test | Proves an inbound adapter against a fake use case |
| Outbound adapter test | Runs the contract suite on an outbound adapter, against the real provider |
| End-to-end test | Proves one critical journey through the UI, with everything real |
| Fake | A working stand-in for something a test can't use for real |
| Wiring, fast or full | Which adapters the scenarios run with: fake or real external services |

"Feature" in product talk (Checkout) often means something bigger, with several use cases. Here that is a **module**; a feature file always specifies one use case.

## Working with agents

| Term | Meaning |
|---|---|
| Convention | A decision made once: where a file goes, what it is called, how it is built |
| Gate | A check that blocks a change until its rule holds |
| Report | A check that only informs |
| Constitution | What is never negotiable: `AGENTS.md` |
| Skill | Instructions for one phase |
| Session | One conversation with an agent, which starts with nothing but the files |
| Context scope | What must be understood |
| Change scope | What must be edited |
| Blast radius | What a mistake can break |

## Between modules

| Term | Meaning |
|---|---|
| Boundary | The line where one module's words and rules end and another's begin |
| Owner | The only module that writes a piece of data and enforces its rules |
| Table file | The definition of a table, in the module that owns it |
| Deployable | One thing you build, ship and run, with one or more modules inside. A web app and its worker, shipped together, are one |
| Event | A fact that a module announces, after it has happened |
| Undo | A new operation that reverses a step already done |
| Outside | What a module calls, or what calls it, and you don't control |

## Migration

| Term | Meaning |
|---|---|
| Legacy code | Code that no module holds yet |
| Characterization test | Records what the code does today, right or wrong, before it moves |
