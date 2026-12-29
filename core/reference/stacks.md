# Stacks: profiles, overlays and the decision interview

seams installs the same rules in every project; only the tools change. This file says how that knowledge is organized, how a skill chooses it, and how the human's setup decisions are asked the same way every time.

## Three layers

| Layer | Holds | Lives in | Example |
|---|---|---|---|
| **Core** | The constitution, skills, reference docs, decision files, the conventions gate, and the gate catalogue: *what* each gate enforces and whether it is required (`gates.md`) | `core/` | "Domain imports nothing" |
| **Language profile** | *Which tool* enforces each gate in one language, base configs, CI workflow, reference module | `stacks/<language>/` | TypeScript: tsc, ESLint, dependency-cruiser, Vitest, QuickPickle |
| **Framework overlay** | Only the differences a framework needs on top of its language profile: folder mapping, extra plugins, config patches, extra rules | `stacks/<language>/<framework>/` | SvelteKit: modules in `src/lib/server/`, svelte-check, Svelte lint plugins, the `$lib` alias, the browser/server zone rule |

An overlay never repeats its profile; it states what changes. A project uses one profile and at most one overlay.

**What is general goes up; facts about one project stay down.** A lesson that would hold in another project of the same kind belongs to the layer where it holds (core, profile or overlay). Facts about one project (module names, baselined violations, vendors, names in its domain) stay in that project's plan and configs. A stack lesson seen in only one project is first recorded as a note in its profile's README; it becomes overlay files once a second project confirms it.

## Manifests

Every profile and overlay has a `stack.json` that the skills read instead of improvising:

```json
{
  "name": "sveltekit",
  "extends": "typescript",
  "detect": {
    "files": ["svelte.config.js"],
    "dependencies": ["@sveltejs/kit"]
  },
  "mapping": {
    "moduleRoot": "src/lib/server/{module}",
    "frameworkFiles": "src/routes/**/+server.ts are entry points: one line that forwards to an inbound adapter",
    "compositionRoots": ["web: src/lib/server/composition.ts", "worker (if any): src/worker/main.ts"]
  },
  "gates": {
    "types": { "tool": "svelte-check + tsc (strict config for modules)", "files": ["tsconfig.strict.json"] },
    "lint": { "tool": "ESLint + eslint-plugin-svelte, Prettier + prettier-plugin-svelte", "files": ["eslint.config.js", ".prettierrc.json"] },
    "architecture": { "tool": "dependency-cruiser", "files": [".dependency-cruiser.cjs", ".dependency-cruiser.aliases.cjs"] }
  },
  "questions": [
    {
      "id": "sveltekit.module-location",
      "ask": "Where do modules live?",
      "options": ["src/lib/server/<module>/", "src/<module>/"],
      "default": "src/lib/server/<module>/",
      "why": "SvelteKit fails the build when browser code imports $lib/server: a free gate."
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `extends` | The profile an overlay builds on (profiles extend nothing) |
| `detect` | Files and dependencies that identify the stack; `seams-assess` and `seams-init` match them |
| `mapping` | How the tree in `architecture.md` maps onto the framework: where modules live, the entry points the framework wants, one composition root per process |
| `gates` | For each gate, by name: the tool, its config files, and `"required": false` when the layer makes an optional gate unavailable or adds one. An overlay lists only the gates it changes |
| `questions` | The standard setup questions this layer always asks, each with options, a recommended default and the reason |

## The decision interview

Setup questions come in two kinds, and both are asked through the migration plan (or, in a new project, by `seams-init`) before any gate is installed:

| Kind | Source | Asked | Examples |
|---|---|---|---|
| **Standard** | Core, then the profile, then the overlay (`questions` in each manifest, and the core list below) | Every time, same wording, with a recommended default | Secrets for real-dependency runs in CI; TypeScript version; where modules live |
| **Discovered** | This project's assessment | When the assessment finds something only the human can decide | An overloaded domain term; a schema shared with another app; a rule hidden in SQL |

Each answer is recorded in the plan (in a new project, in `docs/seams/setup-decisions.md`) with the date and one line of reasoning; a decision that changes a recommendation also records why.

### Core standard questions

| ID | Question | Default |
|---|---|---|
| `core.optional-gates` | Run the optional gate (mutation)? | Yes |
| `core.journeys` | Which critical journeys need an end-to-end test, if the app has a UI? | The main flow, defined in the first slice that touches it, together with its test |
| `core.real-runs` | May CI call real external services for the full wiring and contract suites (needs secrets, may cost money)? | Yes, on pull requests only. A "no" must name another way to run it (a provider sandbox, a scheduled run, a manual run before each release, recorded with the answer); full wiring is never skipped or run on fakes |
| `core.owner` | Who owns the decision files (CODEOWNERS)? | The repository owner |
| `core.agent-identity` | Does the agent act under its own GitHub identity (bot account or GitHub App, non-admin token)? | Yes for teams; for a solo project without one, the agent never merges a pull request that touches protected paths, unless the human says to merge that one (rule in `AGENTS.md`) |
| `core.branch-protection` | Enable branch protection (may need a paid plan on private repositories)? | Yes when available; otherwise CODEOWNERS plus review |
| `core.automated-review` | Does an automated reviewer, such as Copilot, comment on the pull requests? | No, unless one is already on. With one, the agent handles its comments before it asks the human to look |
| `core.hooks` | Keep both local hooks, pre-commit and pre-push? | Yes. Drop one only if it is too slow to live with; the CI server repeats it anyway |
| `core.frozen` (existing apps) | Is anything shared with other consumers frozen (schema, API contract, packages)? | Not frozen; changes for domain or boundary reasons only |
| `core.legacy` (existing apps) | For each gate legacy code fails: relax the rule for legacy, baseline the violations, or fix them first? | Relax or baseline, with counts; never loosen for modules |

## How the skills use this

1. `seams-init` stage 1 installs the core agent layer. No stack decisions yet.
2. `seams-assess` matches `detect` across `stacks/*/stack.json` and `stacks/*/*/stack.json`, picks the profile and overlay (or records that none fits), and fills the plan's **Stack and gates** table and **Setup decisions** (standard questions from the chosen layers, plus discovered questions).
3. The human answers and approves the plan.
4. `seams-init` stage 2 installs exactly the gates in that table, one gate per pull request, applying the answers.
5. In a new project, `seams-brief` comes between the two stages. Then stage 2 of `seams-init` proposes the foundations, where the human chooses the profile and overlay with the rest of what the application is built on, asks the standard questions, and installs all the gates in one pull request.

Until a layer has its `stack.json`, the skills read its README instead and record the gaps as findings for the framework.
