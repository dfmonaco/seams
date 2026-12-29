# seams · TypeScript profile

Node 22+, TypeScript 6.0, ESM. `files/` mirrors a project root: `seams-init` copies it over the project in stage 2, after `core/`, except `src/`.

## What gets installed

| From | To | Notes |
|---|---|---|
| `files/package.json` | `package.json` | Merge `scripts`, `lint-staged`, `dependencies` and `devDependencies` into an existing one. The pre-commit hook fails without the `lint-staged` part |
| `files/tsconfig.json`, `eslint.config.js`, `.prettierrc.json`, `.prettierignore`, `.dependency-cruiser.cjs`, `vitest.config.ts`, `stryker.config.json`, `playwright.config.ts` | project root | One config per gate |
| `files/seams.json` | project root | Path templates for `scripts/gates/conventions.py` (TypeScript defaults) |
| `files/.github/workflows/seams.yml` | `.github/workflows/` | Jobs `fast-lane`, `merge-lane`, `nightly`. `STRIPE_TEST_KEY` belongs to the example: put the keys of your own services there |
| `files/.husky/` | `.husky/` | Hooks: `pre-commit` (types, lint on the changed files, architecture, conventions) and `pre-push` (the fast lane, then the map of an open pull request). `npm install` turns them on |
| `files/scripts/list-imports.mjs` | `scripts/` | Lists the imports with dependency-cruiser, for the architecture map |
| `files/CODEOWNERS.append` | appended to `.github/CODEOWNERS` | Protects this profile's configs and the test wiring |
| `files/fakeable.json`, `journeys.yml` | project root | Replace `core/decisions` examples. The entry in `fakeable.json` belongs to the reference module, so a new project starts with an empty list; no journeys until there is a UI |
| `files/scripts/gates/mutate-changed.mjs` | `scripts/gates/` | Mutation before merge, on the modules that changed |
| `files/scripts/gates/every-test-runs.mjs` | `scripts/gates/` | Fails a test run in which a test did not run |
| `files/src/` | not copied | The payments reference module and its composition root, to read. The first module brings the project's own `src/main.ts`, which `npm start` runs |
| `files/tests/e2e/` | `tests/e2e/` | Empty until there is a journey; the architecture gate reads the folder |
| `files/.gitignore` | merged into `.gitignore` | |

Then: `npm install`, `npm run gates`.

## Commands (fill the AGENTS.md table)

| Purpose | Command |
|---|---|
| Gates, fast lane | `npm run gates` |
| Gates, merge lane | `npm run gates:merge` (needs the test key of each real service, such as `STRIPE_TEST_KEY` in the example) |
| Domain, adapter and use case tests | `npm test` (one Vitest run: `*.test.ts` and the feature files) |
| Map of a change | `npm run arch:map` (compares with `origin/main`, writes `architecture-map.svg`) |
| Map in the pull request | `npm run pr:map` (the pre-push hook runs it) |
| Mark the pull request ready, with its map | `npm run pr:ready` |
| Format | `npm run format` |

## Gate to tool

| Gate | Tool | Script |
|---|---|---|
| Types | `tsc --noEmit`: `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes` | `typecheck` |
| Lint and format | ESLint with typescript-eslint `strictTypeChecked`; disable comments need a reason; only the language itself in `domain/`, `use-cases/` and `interfaces/`, so `fetch`, `process`, timers, the clock and random values fail there; `.skip`, `.only` and `vi.mock` banned, under both names Vitest gives it; `vi.spyOn` also banned in `domain/`, `use-cases/`, `interfaces/` and `features/`; only errors extend a class; `complexity` above 10 fails. Prettier `--check` | `lint` |
| Architecture | dependency-cruiser, one rule per missing arrow of `architecture.md`; `index.ts` exports only inbound interfaces, plain data and table files; a table file holds no adapter; `features/` never imports an outbound interface, so no adapter is written or wrapped there; the full wiring reaches no fake; e2e never imports `src/`; no cycles, between files or between modules | `arch` |
| Conventions | `conventions.py`: the module tree, both sets of four, adapter names and tests, fakes, journeys | `conventions` |
| Domain and adapter tests | Vitest with v8 coverage; `every-test-runs.mjs` fails the run when a test didn't run | `test` |
| Use case tests | QuickPickle (Gherkin inside Vitest), one Vitest project per module; no tag can skip, invert or parallelize a scenario; undefined steps fail | `test` |
| Full wiring | The same feature files with `WIRING=full`; contract suites against Stripe test mode | `test:real` |
| End-to-end | Playwright, one test per journey, through the UI; passes when there are no journeys | `e2e` |
| Mutation | StrykerJS + Vitest runner on `domain/` and `use-cases/`, through domain tests and scenarios; blocks below 80%. Before merge, only the modules that changed | `mutation:changed`, `mutation` (all) |
| Protected files | `CODEOWNERS` + `scripts/setup-branch-protection.sh` | |

## Decisions this profile makes

- **TypeScript 6.0, not 7.** typescript-eslint (8.x) supports TypeScript below 6.1. Move to 7 when it does.
- **Wiring split into `features/support/wiring/fast.ts` and `full.ts`.** Two files let dependency-cruiser prove that the full wiring imports no fake. A single file that picks the wiring could not.
- **Parts are functions that return an object typed by the interface, not classes.** The one class is the QuickPickle world, because the library asks for it.
- **A test asks the provider what happened.** Test mode code lives in `features/support/`, which is protected, and changes only how the request travels: the real adapter is never wrapped. Stripe can't be overloaded on request, so its refusal (429) is played there.
- **Real adapter tests are skipped unless `SEAMS_REAL=1`.** With it set, a missing `STRIPE_TEST_KEY` fails the run instead of skipping, so the merge lane cannot pass silently on fakes.
- **A reporter checks that every test ran, whatever way it was turned off.** `scripts/gates/every-test-runs.mjs` reads the result of the run: `skipIf`, `runIf`, `todo`, `fails` or `context.skip()` all fail it, except in the test of a real outbound adapter without `SEAMS_REAL=1`. Lint only catches some of them, but earlier. An existing app first fixes or deletes its skipped tests.
- **ESLint checks the built-ins, because dependency-cruiser only sees imports.** `no-undef` accepts the names of the language and the short list in `ONLY_CONVERT`. The clock and random values are part of the language, so there it forbids only `new Date()`, `Date.now()` and `Math.random()`; the review looks for the rest.
- **Use case tests run inside Vitest with QuickPickle, not cucumber-js.** Stryker's Cucumber runner (10.1.1) does not start with cucumber-js 12 or 13, so use cases could not be mutation tested. QuickPickle runs each scenario as one Vitest test, which Stryker's Vitest runner can mutate through. vitest-cucumber doesn't work for this, because it makes each step its own test. One runner also means one coverage report and watch mode. QuickPickle deep-merges its tag defaults index by index, so the config overfills each tag list with a never-used tag; lint bans `context.skip()` in feature code.
- **Mutation runs on the modules that changed, not incrementally, and `vitest.related` is off.** Steps load through `setupFiles`, which neither incremental tracking nor related-file lookup follows; cached results could hide a removed assertion.
- **`tsx` only runs `src/main.ts`** (`npm start`); tests run through Vitest.

## Reference module

`files/src/payments/` is a complete module to imitate. It stays in the seams repository: agents read it there for the first module, and then that module takes its place. It has one use case (process payment) with its set of four, one need (payment gateway) with a Stripe adapter and a fake that run the same contract suite, an HTTP adapter with its test, the domain with its tests, and fast and full wiring. The Stripe adapter has a time limit and reports a lost answer as `unknown`, because the card may have been charged. `src/main.ts` is the composition root, on a plain `node:http` server, so no framework is assumed.

## Framework overlays

- [`sveltekit/`](sveltekit/README.md): SvelteKit apps.
