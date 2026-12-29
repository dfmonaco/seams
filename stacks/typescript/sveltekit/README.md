# seams · TypeScript profile · SvelteKit overlay

Only what SvelteKit changes on top of the [TypeScript profile](../README.md). `files/` mirrors an app root: `seams-init` stage 2 copies the profile first, then this overlay over it (merging `package.json`). Manifest: [`stack.json`](stack.json).

## Mapping

| seams | SvelteKit |
|---|---|
| Module | `src/lib/server/<module>/` (SvelteKit fails the build when browser code imports `$lib/server`: a free gate) |
| Entry point | `src/routes/**/+server.ts`: one line that forwards to an inbound adapter |
| Inbound adapter (HTTP) | `src/lib/server/<module>/adapters/inbound/http-<use case>.ts`: a `Request` in, a `Response` out |
| Composition root | `src/lib/server/composition.ts` (web), which builds the adapters the routes import; one more per extra process (`src/worker/main.ts`) |
| Client | `+page.svelte`, components, `$lib` outside `server/`: a client of the HTTP contract, never imports server code |
| Shared test support | `src/lib/server/shared/testing/` (test database, real-dependency switch) |

Three zones, readable from the path: **server only** (`$lib/server/**`, `*.server.ts`, `+server.ts`, `hooks.server.ts`, workers), **browser and server-side rendering** (`.svelte`, `+page.ts`, `+layout.ts`, `hooks.client.ts`, `.svelte.ts`), **shared** (`$lib` outside `server/`, e.g. contract types).

## What gets installed

| From `files/` | Notes |
|---|---|
| `package.json` | Merge its `scripts`, `lint-staged`, `dependencies` and `devDependencies` into the app's; keep SvelteKit's own scripts. `prepare` replaces the app's, because it also runs `svelte-kit sync` |
| `tsconfig.strict.json` | Types. SvelteKit owns `tsconfig.json`; the profile's stricter flags apply to every folder in `src/lib/server/`. Add each legacy folder to its `exclude`, next to `node_modules` (the ratchet) |
| `eslint.config.js`, `.prettierrc.json`, `.prettierignore` | Lint and format, with the Svelte plugins; strict for every module |
| `.dependency-cruiser.cjs`, `.dependency-cruiser.aliases.cjs` | Architecture, with the `$lib` alias, the zone rule, the migration rules and `COMPOSITION_ROOTS` |
| `seams.json` | Conventions: path templates under `src/lib/server/{module}/`. Every folder there is a module, for every gate. Add each legacy folder to `notModules`; the list only shrinks |
| `vitest.config.ts` | Domain, adapter and use case tests: unit tests plus one QuickPickle project per module, `$lib` alias |
| `src/lib/server/shared/testing/` | `connectTestDatabase`, `truncateTables`, `realDependency` |
| `stryker.config.json` | Mutation |
| `playwright.config.ts`, `tests/e2e/` | End-to-end |
| `.github/workflows/seams.yml` | Fast lane with a test Postgres; merge lane with credentials and one retry; a nightly mutation run |
| `CODEOWNERS.append` | Appended to `.github/CODEOWNERS` after the profile's lines: the strict tsconfig, alias file, architecture baseline, Playwright, SvelteKit and Vite configs, and test support |

Then: `npm install`; create the test database (`TEST_DATABASE_URL` in `.env`, migrations in `db/migrations` or change the script); `npm run gates`.

## A route is one line

```ts
// src/lib/server/composition.ts: builds the parts
const processPayment = createProcessPayment({ paymentGateway });
export const handleProcessPayment = httpProcessPayment(processPayment);

// src/routes/payments/+server.ts: the entry point
export const POST = ({ request }) => handleProcessPayment(request);
```

## What SvelteKit needs, and why

- **Types.** Run `svelte-check` (plain `tsc` can't read `.svelte` files) on SvelteKit's `tsconfig.json`, and `tsc` on `tsconfig.strict.json`. The strict config always includes `.svelte-kit/ambient.d.ts`, `.svelte-kit/non-ambient.d.ts` and `src/app.d.ts`, so it has inputs before the first module. SvelteKit's generated config doesn't include `evals/`: when the app has one, add `../evals/**/*.ts` to `include` with `kit.typescript.config`, or the lint gate can't read it.
- **Lint and format.** `eslint-plugin-svelte` and `prettier-plugin-svelte`. Strict rules apply to every module and `src/lib/server/shared/`, and type-aware rules there read `tsconfig.strict.json` (with SvelteKit's tsconfig, `no-unnecessary-condition` contradicts the strict `tsc`: every gate must see the same strictness). The domain, interfaces and use cases also lose the browser and Node.js names that the rest of the app may use. Root `*.config.ts` files are linted without type information. An existing app lists the rules its legacy code fails, with counts, in the legacy relaxations block.
- **Architecture.** The zone rule treats `*.server.ts` as server-only wherever it lives. dependency-cruiser doesn't pick up `$lib` from `.svelte-kit/tsconfig.json`; the alias file fixes it, and `not-to-unresolvable` turns any future unresolved import into a failure instead of a silent pass. ESM-only packages (SvelteKit, svelte) resolve through `exports` with the `svelte`, `import`, `node`, `default` conditions; SvelteKit's generated `./$types` is exempt. Legacy server code shares `src/lib/server/` with the modules, so `notModules` lists the legacy folders and every other folder is a module. A new module can't be forgotten that way: it is under the rules from its first file.
- **Use case tests.** `vitest.config.ts` resolves `$lib` relative to the working directory, not the config file, because Stryker runs tests in a sandbox copy.
- **Mutation.** Stryker's sandbox skips `.svelte-kit/`; the config re-includes the tsconfig files `tsconfig.json` extends.
- **End-to-end.** Playwright builds the app and serves the build on port 3000 (`vite preview`, whose default is 4173) on the test database and never reuses a running one (it would use the development database). Add a second `webServer` entry for a worker process.
- **Monorepo.** If the app lives in a subfolder, configs and scripts stay in it; Git reads hooks from the repository root, so `prepare` becomes `svelte-kit sync && cd .. && husky <app>/.husky || true` and each hook starts with `cd <app>`; CI sets `defaults.run.working-directory` and `cache-dependency-path`; `CODEOWNERS` paths include the subfolder.

## SvelteKit 3

These files were written for SvelteKit 2. One new project has used them with SvelteKit 3.7, with the changes below and no rule loosened. They stay a note until a second project confirms them. SvelteKit 3 still fails the build when browser code imports anything under `src/lib/server/`, where the modules live.

| File | Change for SvelteKit 3 |
|---|---|
| `tsconfig.strict.json` | Remove the two `.svelte-kit/` files from `include`: they are no longer generated |
| `tsconfig.json` (the app's) | Add `tests` to `include`, or the lint gate can't read the end-to-end tests |
| `eslint.config.js` | Remove `svelteConfig`: the configuration lives in `vite.config.ts`, and there is no `svelte.config.js` |
| `.dependency-cruiser.aliases.cjs` | Map `#lib` instead of `$lib`, which no longer exists. The new name comes from `imports` in `package.json`, which dependency-cruiser doesn't read |
| `vitest.config.ts` | Remove the `$lib` alias: Vite reads `imports` by itself |
| `stryker.config.json` | Remove the three `.svelte-kit/` patterns: those files don't exist |

In any version, `dbmate up` fails while `db/migrations` is empty, so a new project skips it in `db:test:prepare` until the first migration.
