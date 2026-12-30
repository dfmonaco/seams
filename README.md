# seams

**An architecture your coding agent can't quietly break.**

Seams is a framework you install in your repository. It teaches the agent to build your application in modules with clear boundaries, and checks every change against them. You approve what to build and the finished pull request.

**[Get started](#get-started)**, or read on to see why it works. The ideas fit any language; the gates are ready for TypeScript today.

![You approve the spec. The agent writes the code, one module at a time, inside architecture boundaries, and gates prove it works. A red gate sends the agent back to fix and retry. When all are green, you approve the pull request. If the agent is stuck or out of scope, it stops and asks you.](docs/images/overview.svg)

## How agents break a codebase

Agents write code faster than anyone can review it. Their mistakes arrive just as fast, and in predictable ways:

![Guesses what you meant: stopped by a spec you approve, before any code exists; Keeps digging: stopped by a way out, it stops and asks when stuck; Proves nothing: stopped by tests that can fail, seen red first, then mutation tested; Bends the check: stopped by protected files, a change needs your approval; Solves it only locally: stopped by boundaries and conventions, checked on every change; Loses the thread: stopped by small modules, one change needs little context. The guards belong to three rules: the human owns intent, deterministic gates, architecture boundaries.](docs/images/failures.svg)

Linters and tests catch part of this. They don't notice that the design is falling apart.

## Fast today, and fast a year from now

Each change works, and makes the next one a little harder. At first you don't notice. Later, every change touches everything, and the agent gets lost as easily as you do:

![Speed of delivery over the life of a project, as three curves that show the idea, not measured data. Without guardrails you start fastest and slow down steadily. With too much process you start slow and stay slow. With balanced guardrails you start a little slower, soon overtake the others, and stay fast.](docs/images/speed.svg)

**Speed and quality are not opposed.** A light guardrail keeps you fast, because you avoid the rework. Seams aims for the green curve: enough control to protect the design, and [no more than the risk needs](#scale-it-to-the-risk).

<sub>The curves on this page show the idea. They are not measured data.</sub>

## The idea: boundaries that are checked

Each module keeps its rules in the middle and its technology at the edges. The rules never mention the database, the AI model or another module. They only say what they need, through an interface, and an adapter provides it.

This is an example: a module that reads payslips and looks for fraud.

![An example module, income-screening. The worker's queue and the page enter through two inbound adapters and two inbound interfaces, which two use cases implement. The process-document use case uses the fraud-flag domain and calls five outbound interfaces; view-screening calls only ScreeningRepository. Each outbound interface is implemented by one adapter, which reaches the documents module, a PDF library, Gemini, the applicant-questions module or Postgres. The domain is the rules, a use case is the steps, inbound interfaces are what the module offers and outbound interfaces are what it needs.](docs/images/module.svg)

You can replace Gemini by writing one new adapter. The rules don't change.

These ideas are not new. What seams adds is the combination: **skills** that build this structure, **gates** that protect it on every change, and **you**, approving where the boundaries go. Here is what that gives you both:

![You gain a project you still understand, even when you didn't write the code: you judge a change by its spec, its rules and its interfaces, a map in the pull request shows when the design changes, and you know where to look because every module has the same shape. The agent gains less context and more focus, because too much to read makes it worse: it reads one module and what the others offer, a gate tells it right away when it crosses a line, and it knows where each piece goes.](docs/images/gains.svg)

## More files, but less to read

You may be thinking: isn't that a lot of extra files? It is. This kind of architecture has always been useful, and it has always had a price: more code to write, more files and more indirection. When people wrote all of it by hand, that was often too much to pay.

Now the agent writes most of that extra code, so the price is much lower. And the boundaries are worth more, because they also keep the agent's context small. They pay off much earlier, even in a smaller project:

![When a boundary pays off, as an idea and not as measured data. What it is worth grows with the complexity and expected change of the project. Before agents, building it cost a lot, so it paid off late. With agents it costs much less, so it pays off much earlier.](docs/images/payoff.svg)

What is left is the reading, and **more files is a real cost only if you have to open them.** Each kind of file answers one question, so you open the one you need:

![The specs say what must happen, the use cases say in what order, the domain holds the rules, and the interfaces say what a module offers and needs. Most of the time you can stop there. Open the adapters when the way it uses the database or the AI changes or breaks, and the tests when one fails.](docs/images/reading.svg)

## One shape, so a script can check it

A module connects to everything else in two ways: **what it offers and what it needs.** Each one has a spec that you approve:

![Two specs side by side. What the module offers: a feature file, one per use case. Example, process-payment.feature: an order is charged at most once; given a pending order that the customer paid, when the customer pays again, then the order was charged once. What the module needs: a contract suite, one per need. Example, payment-gateway.contract.ts: it charges a positive amount, it charges the same order only once, it reports a declined charge as declined, it reports a lost answer as unknown. The same: both are written before the code, in the module&#x27;s own words, approved by you, and run as tests. Different: a feature file runs on the use case, and a contract suite runs on every adapter, the fake too.](docs/images/two-specs.svg)

The spec never comes alone. Everything a module offers or needs has **the same four files**:

![The four files of each side. Spec, what must be true: process-payment.feature inbound, payment-gateway.contract.ts outbound. Test, runs the spec: process-payment.steps.ts, and stripe-payment-gateway.test.ts. Interface, what can be called: process-payment-interface.ts, and payment-gateway.ts. Code, does the work: the use case process-payment.ts, and the adapter stripe-payment-gateway.ts. Each side has one name and each file has one place, so a script can tell which one is missing.](docs/images/four-files.svg)

**This convention is what lets a script check the architecture.** Without it, nothing says which file should exist, so nothing can be missing. With it, the same questions work for every module, in both directions:

![What each gate asks on both sides. Conventions: does each use case have its four files; does each need have its four files and a real adapter. Architecture: does the use case import only the domain and the interfaces; is an adapter the only place that reaches a library or another module. Tests: does the use case do what its feature file says; does every adapter, the fake too, keep what its contract says. Protected files: did you approve this change to the feature file, or to the contract suite.](docs/images/shape-gates.svg)

A gate doesn't guess: the same files always give the same answer, and it says what to fix. This is the real output after deleting two of those files:

```
conventions gate: 2 problem(s)
  - use case 'process-payment': missing src/payments/features/steps/process-payment.steps.ts
  - need 'payment-gateway': missing src/payments/interfaces/outbound/payment-gateway.contract.ts
```

A complete set isn't proof that the content is good: a spec can miss a case, and a test can check too little. That is why there are more gates, a review, and you.

## The gates: ten checks on every change

**A gate is an automatic check that blocks a change until its rule holds.** An instruction to an agent works most of the time. A gate checks the same rule the same way, every time. Each one answers one question:

![Ten gates, grouped by what they protect. Code: types, and lint and format. Structure: architecture asks if every import points the allowed way, and conventions asks if every piece has its spec, test and place. Behavior: domain and adapter tests, use case tests, full wiring with the real services, and end-to-end. The tests: mutation asks if the tests would notice a broken rule. Specs and gates: they are protected files, and need your approval to change.](docs/images/gates.svg)

Most of them are tools you already know, set up to work together. The two in **Structure** are the ones that protect the architecture: they know what each folder may import, and what every module must have.

### The fastest gates run first

An agent fixes alone what it learns in seconds. So the fast gates run on every commit, and the slow ones wait until the pull request is ready:

![When each gate runs. On a commit, in seconds, on your machine: types, lint and format, architecture and conventions. On a push, in about a minute, on your machine and again on the server: the same four, plus domain and adapter tests and use case tests. When the pull request is ready to merge, in several minutes, on the server: full wiring, end-to-end and mutation. On the merge, you: protected files.](docs/images/lanes.svg)

The server runs the fast ones again, because a check on your machine can be skipped.

### A gate says what is allowed, not what is forbidden

**A gate stops only what it looks for.** A list of what is forbidden misses the case that nobody thought of. A list of what is allowed stops it too:

![The same rule written in two ways. Say what is forbidden: a use case can't import adapters or tests. An adapter is stopped, a test is stopped, and the database library gets through, because nobody thought of it. Say what is allowed: a use case may import only the domain and the interfaces. An adapter, a test and the database library are all stopped.](docs/images/allowed.svg)

So the rules in seams list what may pass, wherever the tool can do it: what each folder may import, where a file may be, what may be faked. Everything else fails until you allow it.

### The last gate is you

**An agent that can change the rules can pass any gate.** So the specs, the list of fakes and the settings of the gates are [protected files](core/reference/gates.md#protected-files): GitHub merges a change to them only after you approve it. That needs two things:

- **The agent has its own GitHub account**, without admin rights.
- **Branch protection is on**, and asks for your review of those files. It also stops a merge while a gate is red. On a free GitHub plan it works only in public repositories; a private one needs a paid plan.

![If the agent uses your account, GitHub sees your pull request, nobody can approve their own, and the gate is only a promise. If the agent has its own account, GitHub sees the agent's pull request, asks you to approve, and without your approval it doesn't merge.](docs/images/two-accounts.svg)

You can start without them. Then the agent's instructions say never to merge a protected file without your word, and that is trust, not a gate.

## Why you can trust the tests

**The agent writes the tests too, so green tests alone prove little.** The easy way to a green test is to replace the hard part with a fake. So seams fakes only what would make a test slow or unreliable:

![What is real and what is faked in a test. External services, such as payments, email or an AI model: faked, because they are slow, cost money or change their answer. The clock and randomness: faked, because every run would be different. Your database and files: real, because a fake would hide real mistakes, such as a wrong query. Your other modules: real, because a fake would hide that the two don't fit. The use case: faked only in the test of its inbound adapter, because its own scenarios already prove it.](docs/images/fakes.svg)

**You decide what may be faked.** When a spec needs a new service, the agent proposes a fake with its reason, and it goes into `fakeable.json` only if you approve it. A fake that isn't on the list doesn't pass the gates:

```json
{
  "interface": "payments/PaymentGateway",
  "fake": "FakePaymentGateway",
  "reason": "Third-party service we don't own; real calls need network and a Stripe account.",
  "real": "StripePaymentGateway",
  "aiModel": false
}
```

**A fake is a claim about the real service, so it has to prove it.** Both run the same contract suite: the fake on every push, and the real one before a merge. A good fake also fails the way the real one does. One that always works would hide every rule about failure.

**And who tests the tests?** The mutation gate breaks the code on purpose, for example by changing `>` to `>=`, and expects a test to fail. If none does, nothing was protecting that rule. It finds weak tests, but not a scenario that nobody wrote: that is why you read the spec.

Together, this is what makes a test worth trusting, and who makes sure of it:

![What makes a test useful, who applies it and who checks it. Every part has its own test: the agent writes the four files, and the conventions gate checks them. Only what you allowed is faked: you own the list, and the conventions gate checks it. A fake behaves like the real service: both run the same contract suite, checked by full wiring. The test notices a broken rule: the agent adds tests until it does, checked by the mutation gate. No gate can fully check the other three. The test failed before it passed: the agent writes it before the code, and mutation finds only some that never could fail. It checks the right thing: you approve the spec, and a fresh agent reviews. It didn't change to make the code pass: the agent's rules forbid it, checked by the review and you.](docs/images/trust-tests.svg)

## Why you can trust the boundaries

**Ignoring what is behind an interface is safe only if someone else is watching it.** The gates watch the shape of the code. An agent with a fresh context, which didn't write it, reviews what it means. Then you decide:

![A principle says what is right, the skills tell the agent how to build it, the gates check the shape, a fresh agent reviews the meaning, and you decide. When something is wrong, it goes back to the agent. The gates block a rule that imports the database, a module that reaches inside another, a use case without a spec or a test, and an adapter that breaks its promise. They can&#x27;t see a business rule that hides in an adapter, or SQL text that changes another module&#x27;s table: the fresh agent looks for those. Whether the modules are the right ones is your decision.](docs/images/trust.svg)

## Your eyes, only where they are needed

Agents multiply; you don't. So seams asks for your attention at two moments, and prepares both for you.

### One use case at a time

In a new project, the brief splits the work into slices, and each slice into use cases. A slice ends in something you can try. **Each use case has one spec, one branch and one pull request**, and takes two sessions: in the first you agree on the spec with the agent, and in the second it builds alone.

![The project is a list of slices, in order. One slice is a few use cases that end in something you can try, for example place-order, cancel-order and list-orders. One use case has one spec, one branch and one pull request. Session 1 is the spec, with you: the agent asks and drafts, and you approve the spec. Session 2 is the build, without you: code and tests, gates, review and fixes. On GitHub, the pull request is ready, with its decisions, and you approve and merge. Then open a new session and say Continue for the next use case.](docs/images/one-use-case.svg)

Every session ends by telling you what comes next. Usually, you open a new one and say **"Continue"**: the state of the project is in its files, so you don't have to explain anything.

### At the start: you approve a spec

**You own what correct means; the agent owns how to build it.** An instruction always leaves gaps, and an agent fills them with plausible guesses. So it interviews you first, and closes the gaps before any code exists:

![You describe the behavior in your own words. The agent interviews you and finds edge cases, then drafts the scenarios. You approve them, and the spec is fixed. The agent implements until the scenarios pass. If a scenario looks wrong, it stops and asks you.](docs/images/conversation.svg)

You don't write the spec, but you can read it, and so can a machine. It runs as a test, and a change to it needs your approval:

![The spec of the use case process payment, with notes. One file specifies one use case. It has two rules, each one sentence: amounts must be positive, and a failed charge is reported with its reason. Each rule has a scenario, an example in the words of the business, with one action: given a pending order, when the customer pays 0, then the payment is rejected.](docs/images/feature.svg)

Read it with three questions:

- **Do the rules say what you want?** Read only the rules first. The examples come after.
- **Would anyone be unhappy with a result?** Each example says what someone gets in the end.
- **What isn't there?** Ask what happens when something fails, is missing, or comes twice. The gates only prove what the spec says, so they can't ask this for you. When a spec changes, ask also what it no longer proves.

### In between: the agent works alone, and stops for three reasons

- **The spec looks wrong**, or can't be built as written.
- **The change grows** beyond what you agreed: another module, a migration, security.
- **The same gate is still red** after three attempts.

**An approved spec can still miss something.** So when the gates are green, an agent that didn't write the code reviews it and looks for what they can't see. When the spec doesn't cover a case, the agent doesn't interrupt you: it takes the simplest safe option, and tells you at the end.

### At the end: you review the shape of the change

The gates already checked the lines. What they can't judge is the design, so the pull request comes with a map of what changed in the architecture. This is an example, with the questions it answers:

![The architecture map of an example pull request, with four questions it answers. Did it change what a module offers? Yes, its index file changed. What did it add? One use case and one table definition. Do modules have a new connection? None. What did it remove? Two old files.](docs/images/review.svg)

A script draws the map from the code, never the agent, so you can compare it with what the agent says it did. The description also lists **every decision the agent made alone**, with its reason and the riskiest first, and **what was not checked**. Merging approves them, or you ask for a change.

## No single check is enough

**Every check misses something, and that is expected.** What one can't see, another one looks for:

![Five checks in a row, each with what it can't see. You approve the spec, but can't see a scenario that nobody wrote. The tests prove the spec, but can't see if the spec is right. The other gates check the shape, but can't see what the code means. A fresh agent tries to break it, but can't see if this is what you want. You approve the change, and look at the map and at what was not checked.](docs/images/checks.svg)

The first and the last are you. No tool can replace those two.

## Scale it to the risk

Not every change needs the whole process. **The more risk, the more steps.** Whatever you merge passes the gates:

![An experiment you will throw away: implement, with types and lint only. A trivial change, such as copy, config or a rename: implement, all ten gates, and you approve the change. A routine feature, the default: specify, you approve the spec, implement, refine, all ten gates, review, and you approve the change. Critical logic, such as money, access and concurrency: the same steps, with some gates stricter, and you also review the rules.](docs/images/risk.svg)

**When not to use seams:** for a prototype you will throw away. It adds files, tests and a little process, and that pays off only in software you will keep changing.

## How it gets into your project, and stays there

The boundaries come before the code they protect, in a new project and in an existing one:

![New project: install the rules and skills; the agent asks you about the application and proposes the modules in a brief; you approve the brief, and then the foundations, what to build it on; the gates go in, strict from the start; then the agent builds one use case at a time, after you approve its spec, and you approve each change. Existing project: install the rules and skills; the agent assesses the code and proposes the modules; you approve the plan; the gates go in, strict for modules only; then the agent moves one slice at a time, after you approve its spec, and you approve each change.](docs/images/install.svg)

In a new project, the agent first interviews you and writes a short brief: a diagram of the modules, with what each one does and owns, and the slices to build them in. Modules are the most expensive decision to change later, and no gate can tell if they are the right ones. So you approve them before the first spec.

Then you choose **the foundations** together: what the application is built on, from the framework to the hosting, and what a library or a service does for it. The agent compares two or three options, with what each one gives and costs in your project, and writes your choice in one table. You write only what makes your application different. You approve that table once, too.

In an existing project, old code keeps working under relaxed rules. Each slice pins its current behavior with tests, moves into a module, and from then on follows every rule. The tests pin the bugs too, because while the code moves, every difference is a mistake. The fixes come after the move, as changes you approve.

## Get started

Clone this repository next to your project:

```sh
git clone https://github.com/dfmonaco/seams.git
```

Then open your project with your coding agent and ask:

> Read `../seams/core/skills/seams-init/SKILL.md` and use it to install seams in this project.

Seams is not tied to one AI tool: the rules live in `AGENTS.md` and the skills in `.agents/skills/`, with links for Claude Code. That fits Claude Code, OpenCode and Codex; other tools that read those two places should work too.

In a new project, two or three sentences about what you want to build are enough to start.

From then on, open a new session and say **"What's next?"** to know where the project is, or **"Continue"** to go on from there.

In an existing application, this first step changes none of your code.

The core works with any stack. The tools that run the gates come from a stack profile, and today there is one: [TypeScript](stacks/typescript/README.md), with an addition for [SvelteKit](stacks/typescript/sveltekit/README.md).

## Learn more

- [Workflow](core/reference/workflow.md): the phases, and how to scale them to the risk
- [Architecture](core/reference/architecture.md): where each piece of code goes, and what it may import
- [Specifications](core/reference/specifications.md) and [testing](core/reference/testing.md): what you approve, and how it is proved
- [Gates](core/reference/gates.md): the ten gates, when each one runs, and how agents try to cheat them
- [Migration](core/reference/migration.md): bringing in an existing application
- [Stack profiles](stacks/README.md): how to add a language or framework

## License

[MIT](LICENSE)

---

The name comes from Michael Feathers: a *seam* is a place where you can change behavior without editing the code around it. The interfaces between modules are those places.
