# Stack profiles

One folder per language (`stacks/typescript/`, `stacks/go/`, ...), with framework overlays inside it (`stacks/typescript/sveltekit/`). See `core/reference/stacks.md` for the layers, the `stack.json` manifest and the setup decision interview. `core/` says *what* each gate enforces; a stack profile says *which tool* enforces it and how. `seams-init` copies `core/` first (stage 1, the agent layer), then the chosen profile (stage 2, the gates).

## What a profile must provide

| Item | Purpose |
|---|---|
| `README.md` | What the profile installs, where each file goes, and the commands below |
| `seams.json` | Path templates for the conventions gate (see `core/scripts/gates/seams.example.json`) |
| Commands | `gates` (the fast lane), `gates:merge` (the merge lane) and the test commands, to fill the Commands table in `AGENTS.md` |
| Tool configs | One per gate: types, lint and format, architecture rules, test runners, mutation, end-to-end |
| Rules that read imports | What `conventions.py` can't see: what each folder may import, and that the full wiring reaches no fake |
| CI workflow | `.github/workflows/seams.yml` with jobs named exactly `fast-lane` (every push), `merge-lane` (pull requests that are ready for review) and `nightly` (scheduled), so the branch protection script can require them |
| Hooks | Pre-commit (seconds) and pre-push (the fast lane) |
| Architecture map | The `listImports` command in `seams.json`: it takes a project folder and prints its files and imports as JSON. `core/scripts/` draws the map from that, the same in every stack. Plus the ready command, and the line in the pre-push hook that keeps the map up to date |
| CODEOWNERS additions | The profile's tool config paths, appended to `core/decisions/CODEOWNERS` |
| Reference module | One small, complete module (payments: process payment) that agents read and imitate until the project has its own. It is never copied into a project |
| Folder mapping | Where modules live, where the entry points are and how files are named (for example Rails' `app/`). The tree inside a module never changes |

## Gate-to-tool checklist

Each profile fills in this table in its README.

| Gate | Tool |
|---|---|
| Types | |
| Lint and format | |
| Architecture | |
| Conventions | `scripts/gates/conventions.py` + rules that read imports |
| Domain and adapter tests | |
| Use case tests | |
| Full wiring | |
| End-to-end | |
| Mutation | |
| Protected files | `CODEOWNERS` + `scripts/setup-branch-protection.sh` |
